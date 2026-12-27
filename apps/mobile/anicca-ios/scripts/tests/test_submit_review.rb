require "minitest/autorun"
require "yaml"

module SharedValues
  IPA_OUTPUT_PATH = :ipa
end

module Spaceship
  module ConnectAPI
    class App
      class << self
        attr_accessor :instance
        def find(*) = instance
      end
    end

    class Build
      def self.all(app_id:, version:, build_number:, platform:)
        App.instance.steps << [:lookup, app_id, version, build_number, platform]
        App.instance.candidates
      end
    end

    class AppStoreVersion
      def self.get(app_store_version_id:)
        App.instance.steps << [:read, app_store_version_id]
        target = App.instance.editable.dup
        target.app_version_state = App.instance.review_state if App.instance.submission
        if App.instance.submission && App.instance.post_release_type
          target.release_type = App.instance.post_release_type
        end
        raise "wrong version" unless target.id == app_store_version_id
        target
      end
    end
  end
end

# Execute the real lane while replacing Fastlane's external actions.
class ReviewLane
  attr_reader :lanes, :submission, :steps
  attr_accessor :ipa_build, :review_state, :candidates, :content_rights_declaration, :ignore_update
  attr_accessor :post_release_type
  attr_reader :uploaded
  Candidate = Struct.new(:version, :app_version, :processing_state, :expired, :uses_non_exempt_encryption, :platform, :id)

  def initialize
    @lanes = {}
    @steps = []
    @ipa_build = "999"
    @review_state = "WAITING_FOR_REVIEW"
    @content_rights_declaration = "USES_THIRD_PARTY_CONTENT"
    @candidates = [Candidate.new("999", "2.0.0", "VALID", false, false, "IOS", "build-id")]
    Spaceship::ConnectAPI::App.instance = self
    instance_eval(File.read(File.expand_path("../../fastlane/Fastfile", __dir__)))
  end

  def default_platform(*) = nil
  def platform(*) = yield
  def desc(*) = nil
  def lane(name, &block) = @lanes[name] = block
  def app_store_connect_api_key(*)
    @steps << :auth
    :test_key
  end
  def id = "app-id"
  def lane_context = {ipa: "offline.ipa"}
  def upload_to_app_store(**options) = @uploaded = options
  def build = @steps << :build
  def upload = @steps << :upload
  def get_ipa_info_plist_value(key:) = key == "CFBundleVersion" ? ipa_build : "2.0.0"
  def wait_for_processing(build_number:) = @steps << [:wait, build_number]
  def submit_review(**options) = lanes.fetch(:submit_review).call(options)
  def deliver(**options)
    raise "duplicate delivery" if @submission
    @steps << :submit
    @submission = options
  end
  def notification(*) = nil
  attr_accessor :active_review, :editable, :draft_review
  def get_in_progress_review_submission(platform:) = active_review
  def get_edit_app_store_version(platform:) = editable
  def get_ready_review_submission(platform:, includes:) = draft_review
end

module UI
  def self.user_error!(message) = raise(message)
  def self.important(*) = nil
  def self.success(*) = nil
end

class SubmitReviewTest < Minitest::Test
  Build = Struct.new(:version, :id)
  Version = Struct.new(:version_string, :release_type, :app_version_state, :build_number) do
    def get_build = Build.new(build_number, "build-id")
    def update(attributes:)
      app = Spaceship::ConnectAPI::App.instance
      app.steps << [:update, id, attributes]
      self.release_type = attributes[:release_type] unless app.ignore_update
    end
    def id = "version-id"
    def platform = "IOS"
  end

  def test_workflow_serializes_dispatches_and_requires_exact_target
    workflow = YAML.load_file(File.expand_path("../../../../../.github/workflows/anicca-ios-submit-appstore.yml", __dir__))
    assert_equal false, workflow.fetch("concurrency").fetch("cancel-in-progress")
    inputs = (workflow["on"] || workflow[true]).fetch("workflow_dispatch").fetch("inputs")
    %w[marketing_version build_number].each do |key|
      assert_equal true, inputs.fetch(key).fetch("required")
      refute inputs.fetch(key).key?("default")
    end
  end

  def test_workflow_selects_and_validates_release_before_key_installation
    workflow = YAML.load_file(File.expand_path("../../../../../.github/workflows/anicca-ios-submit-appstore.yml", __dir__))
    choice = (workflow["on"] || workflow[true]).dig("workflow_dispatch", "inputs", "release_type")
    assert_equal "choice", choice.fetch("type")
    assert_equal "MANUAL", choice.fetch("default")
    assert_equal %w[MANUAL AFTER_APPROVAL], choice.fetch("options")
    job = workflow.dig("jobs", "submit_app_store")
    assert_equal '${{ inputs.release_type }}', job.dig("env", "RELEASE_TYPE")
    steps = job.fetch("steps")
    assert_equal ".", steps.first["working-directory"] # App directory does not exist before checkout.
    validation = steps.first.fetch("run")
    env = {"MARKETING_VERSION" => "2.0.0", "BUILD_NUMBER" => "999"}
    %w[MANUAL AFTER_APPROVAL].each do |value|
      assert system(env.merge("RELEASE_TYPE" => value), "bash", "-c", validation)
    end
    ["", "PENDING", "MANUAL "].each do |value|
      refute system(env.merge("RELEASE_TYPE" => value), "bash", "-c", validation)
    end
    assert_includes steps.last.fetch("run"), 'release_type:"${RELEASE_TYPE}"'
  end

  def test_release_choice_applies_to_the_selected_version_in_both_lanes
    [:submit_review, :full_release].each do |lane|
      %w[MANUAL AFTER_APPROVAL].each do |choice|
        runner = ReviewLane.new
        automatic = choice == "AFTER_APPROVAL"
        initial = automatic ? "MANUAL" : "AFTER_APPROVAL"
        runner.editable = Version.new("2.0.0", initial, "PREPARE_FOR_SUBMISSION", "999")
        runner.lanes.fetch(lane).call(version: "2.0.0", build_number: 999, release_type: choice)
        assert_equal [[:lookup, "app-id", "2.0.0", "999", "IOS"],
                      [:update, "version-id", {release_type: choice}],
                      [:read, "version-id"], :submit, [:read, "version-id"]], runner.steps.last(5)
        assert_equal automatic, runner.submission[:automatic_release]
        assert_equal false, runner.submission[:reject_if_possible]
      end
    end
  end

  def test_invalid_release_type_stops_before_authentication_or_build
    [:submit_review, :full_release].each do |lane|
      [nil, "", " ", "manual", "AFTER_APPROVAL ", "SCHEDULED", true].each do |choice|
        runner = ReviewLane.new
        runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
        assert_raises(RuntimeError) do
          runner.lanes.fetch(lane).call(version: "2.0.0", build_number: 999, release_type: choice)
        end
        assert_empty runner.steps
      end
    end
  end

  def test_after_approval_requires_matching_readback_before_and_after_delivery
    [true, false].each do |before|
      runner = ReviewLane.new
      runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
      runner.ignore_update = before
      runner.post_release_type = "MANUAL"
      error = assert_raises(RuntimeError) do
        runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999, release_type: "AFTER_APPROVAL")
      end
      assert_match(/AFTER_APPROVAL/, error.message)
      assert_equal (before ? 0 : 1), runner.steps.count(:submit)
    end
  end

  def test_active_review_or_unverified_target_never_reaches_deliver
    [[true, "2.0.0", "PREPARE_FOR_SUBMISSION"], [false, nil, nil],
     [false, "1.0.0", "PREPARE_FOR_SUBMISSION"], [false, "2.0.0", nil],
     [false, "2.0.0", "WAITING_FOR_REVIEW"]].each do |active, version, state|
      runner = ReviewLane.new
      runner.active_review = active
      runner.editable = Version.new(version, "MANUAL", state) if version
      assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
      assert_nil runner.submission
    end
  end

  def test_ready_draft_with_items_stops_before_metadata_changes
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
    runner.draft_review = Struct.new(:items).new([:existing_item])
    assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
    assert_nil runner.submission
  end

  def test_automatic_release_readback_stops_without_resubmission
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "AFTER_APPROVAL", "PREPARE_FOR_SUBMISSION", "999")
    runner.ignore_update = true
    error = assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
    assert_match(/MANUAL/, error.message)
    assert_nil runner.submission
  end

  def test_invalid_or_missing_build_and_declarations_stop_before_writes
    [[:app_version, "1.9.6"], [:version, "998"], [:processing_state, "INVALID"],
     [:expired, true], [:expired, nil], [:platform, "MAC_OS"], [:uses_non_exempt_encryption, nil],
     [:rights, nil], [:missing, nil], [:ambiguous, nil]].each do |field, value|
      runner = ReviewLane.new
      runner.editable = Version.new("2.0.0", "AFTER_APPROVAL", "PREPARE_FOR_SUBMISSION", "999")
      case field
      when :rights then runner.content_rights_declaration = value
      when :missing then runner.candidates.clear
      when :ambiguous then runner.candidates *= 2
      else runner.candidates.first[field] = value
      end
      assert_raises(RuntimeError, field.to_s) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
      assert_empty runner.steps.grep(Array).select { |step| step.first == :update }
      assert_nil runner.submission
    end
  end

  def test_unidentified_or_non_ios_target_never_reaches_update
    [:id, :platform].each do |field|
      runner = ReviewLane.new
      runner.editable = Version.new("2.0.0", "AFTER_APPROVAL", "PREPARE_FOR_SUBMISSION", "999")
      runner.editable.define_singleton_method(field) { nil }
      assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
      assert_empty runner.steps.grep(Array).select { |step| step.first == :update }
      assert_nil runner.submission
    end
  end

  def test_manual_release_changes_only_the_selected_version_after_build_validation
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "AFTER_APPROVAL", "PREPARE_FOR_SUBMISSION", "999")
    runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999)
    assert_equal [:auth, [:lookup, "app-id", "2.0.0", "999", "IOS"],
                  [:update, "version-id", {release_type: "MANUAL"}],
                  [:read, "version-id"], :submit, [:read, "version-id"]], runner.steps
  end

  def test_upload_only_never_changes_the_store_version
    runner = ReviewLane.new
    runner.lanes.fetch(:upload).call
    assert_equal true, runner.uploaded[:skip_app_version_update]
    assert_equal true, runner.uploaded[:skip_metadata]
    assert_equal false, runner.uploaded[:submit_for_review]
  end

  def test_unconfirmed_review_state_does_not_allow_success_or_resubmission
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
    runner.review_state = "READY_FOR_REVIEW"
    assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
    assert_equal 1, runner.steps.count(:submit)
  end

  def test_explicit_version_and_build_reach_submission
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
    runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999)

    assert_equal true, runner.submission[:skip_metadata]
    assert_equal true, runner.submission[:skip_app_version_update]
    assert_equal({}, runner.submission[:submission_information])
    assert_empty runner.steps.grep(Array).select { |step| step.first == :update }
    assert_equal "2.0.0", runner.submission[:app_version]
    assert_equal false, runner.submission[:automatic_release]
    assert_equal false, runner.submission[:reject_if_possible]
    assert_equal "999", runner.submission[:build_number]
  end

  def test_missing_or_implicit_targets_stop_before_any_action
    [:submit_review, :full_release].each do |lane|
      [{}, {version: "2.0.0"}, {build_number: 999}, {version: "2.0.0", build_number: "latest"},
       {version: "2.0.0", build_number: ""}, {version: "2.0.0", build_number: "999\n"},
       {version: "2.0.0-beta", build_number: 999}].each do |options|
        runner = ReviewLane.new
        runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
        assert_raises(RuntimeError) { runner.lanes.fetch(lane).call(options) }
        assert_empty runner.steps
        assert_nil runner.submission
      end
    end
  end

  def test_readback_cannot_claim_success_for_another_build
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "998")
    error = assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
    assert_match(/before retrying/, error.message)
    assert_equal "999", runner.submission[:build_number]
  end

  def test_full_release_checks_before_build_and_upload_and_pins_processing
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION", "999")
    release = runner.lanes.fetch(:full_release)
    runner.active_review = true
    assert_raises(RuntimeError) { release.call(version: "2.0.0", build_number: 999) }
    refute_includes runner.steps, :build
    runner.active_review = false
    runner.ipa_build = "998"
    assert_raises(RuntimeError) { release.call(version: "2.0.0", build_number: 999) }
    refute_includes runner.steps, :upload
    runner.ipa_build = "999"
    release.call(version: "2.0.0", build_number: 999)
    assert_includes runner.steps, [:wait, "999"]
    assert_equal "999", runner.submission[:build_number]
  end
end

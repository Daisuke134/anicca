require "minitest/autorun"
require "yaml"

module Spaceship
  module ConnectAPI
    class App
      class << self
        attr_accessor :instance
        def find(*) = instance
      end
    end

    class AppStoreVersion
      def self.get(app_store_version_id:)
        target = App.instance.editable
        raise "wrong version" unless target.id == app_store_version_id
        target
      end
    end
  end
end

# Execute the real lane while replacing Fastlane's external actions.
class ReviewLane
  attr_reader :lanes, :submission

  def initialize
    @lanes = {}
    Spaceship::ConnectAPI::App.instance = self
    instance_eval(File.read(File.expand_path("../../fastlane/Fastfile", __dir__)))
  end

  def default_platform(*) = nil
  def platform(*) = yield
  def desc(*) = nil
  def lane(name, &block) = @lanes[name] = block
  def app_store_connect_api_key(*) = :test_key
  def latest_testflight_build_number(*) = 390
  def get_version_number(*) = "1.9.6"
  def deliver(**options)
    raise "duplicate delivery" if @submission
    @submission = options
  end
  def notification(*) = nil
  attr_accessor :active_review, :editable
  def get_in_progress_review_submission(platform:) = active_review
  def get_edit_app_store_version(platform:) = editable
end

module UI
  def self.user_error!(message) = raise(message)
  def self.important(*) = nil
  def self.success(*) = nil
end

class SubmitReviewTest < Minitest::Test
  Version = Struct.new(:version_string, :release_type, :app_version_state) do
    def id = "version-id"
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

  def test_automatic_release_readback_stops_without_resubmission
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "AFTER_APPROVAL", "PREPARE_FOR_SUBMISSION")
    error = assert_raises(RuntimeError) { runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999) }
    assert_match(/MANUAL/, error.message)
    assert_equal false, runner.submission[:automatic_release]
  end

  def test_explicit_version_and_build_reach_submission
    runner = ReviewLane.new
    runner.editable = Version.new("2.0.0", "MANUAL", "PREPARE_FOR_SUBMISSION")
    runner.lanes.fetch(:submit_review).call(version: "2.0.0", build_number: 999)

    assert_equal "2.0.0", runner.submission[:app_version]
    assert_equal false, runner.submission[:automatic_release]
    assert_equal false, runner.submission[:reject_if_possible]
    assert_equal "999", runner.submission[:build_number]
  end

  def test_default_version_and_build_reach_submission
    runner = ReviewLane.new
    runner.editable = Version.new("1.9.6", "MANUAL", "PREPARE_FOR_SUBMISSION")
    runner.lanes.fetch(:submit_review).call({})

    assert_equal "1.9.6", runner.submission[:app_version]
    assert_equal "390", runner.submission[:build_number]
  end
end

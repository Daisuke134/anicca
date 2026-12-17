import ael
import ael.impl
import ael.ref

# Manager is the one model: given a person's history and a candidate stimulus it
# predicts how state and behaviour change, so the intervention that helps can be
# chosen, delivered and measured. AEL covers the places where a clean PR can
# compile, pass local tests and still silently break something costly:
#
#   manager_ontology    what a decision is allowed to say
#   manager_api         what a caller of the model actually receives
#   manager_simulation  how a simulated response is produced and validated
#   ceo_economics       how spend follows measured money, not narrated money
#
# The iOS app (apps/mobile, Swift) is not indexed by AEL, and everything else in
# this repository is ignored in .ael/kcl.mod until it is onboarded.

ael.Component("manager") {
    title = "Manager behaviour model"
    statement = "Manager predicts how a person's state and behaviour respond to a stimulus so the intervention that helps can be chosen and measured."
    runtime = "python3"
}

ael.Component("manager_ontology") {
    title = "Behavioural ontology"
    statement = "Defines the closed vocabulary of suffering states, surfaces, intervention types and outcome channels every Manager decision is expressed in."
    runtime = "python3_library"
    parent = ref.component("manager")
    forbids = [
        ael.Forbid(ref.component("manager_api")) {reason = "The shared vocabulary must stay importable by every surface without pulling serving code into it."},
        ael.Forbid(ref.component("manager_simulation")) {reason = "The shared vocabulary must stay importable by every surface without pulling simulation code into it."},
    ]
}

impl.Bind(ref.component("manager_ontology")) {
    owns = [impl.glob("models/manager/ontology/**")]
}

ael.Component("manager_api") {
    title = "Manager serving API"
    statement = "Serves Manager decisions over FastAPI (score, intervene, generate, chat completions, decision ingest) to the app and external callers."
    runtime = "python3_fastapi_service"
    parent = ref.component("manager")
    preserves = [ref.invariant("served_decision_has_one_source"), ref.invariant("unavailable_backend_refuses_instead_of_faking")]
}

impl.Bind(ref.component("manager_api")) {
    owns = [impl.glob("models/manager/api/**")]
}

ael.Component("manager_simulation") {
    title = "Simulation engine"
    statement = "Produces simulated responses from digital twins and intervention gyms so outcomes can be estimated and audited before any real trial."
    runtime = "python3_library"
    parent = ref.component("manager")
    preserves = [ref.invariant("simulation_fails_closed_without_real_evidence")]
}

impl.Bind(ref.component("manager_simulation")) {
    owns = [impl.glob("models/manager/simulation/**")]
}

ael.Component("ceo_economics") {
    title = "CEO allocation and unit economics"
    statement = "Computes loop allocation, budget and unit economics from measured usage, cost and revenue so only evidenced profitability moves spend."
    runtime = "python3_library"
}

impl.Bind(ref.component("ceo_economics")) {
    owns = [impl.glob("lib/**")]
}

# --- Intent -----------------------------------------------------------------

ael.Invariant("decision_taxonomy_is_closed") {
    title = "Decision taxonomy is closed"
    statement = "Rejects any decision naming a suffering state, surface, intervention or outcome channel outside the declared sets."
    category = "consistency"
    scope = [ref.component("manager_ontology")]
}

impl.Bind(ref.invariant("decision_taxonomy_is_closed")) {
    verified_by = [impl.symbol("BehavioralOntologyTest::test_validates_known_ontology_and_rejects_unknown_or_conflated", file = "models/manager/ontology/tests/test_taxonomy.py")]
}

ael.Invariant("served_decision_has_one_source") {
    title = "Served decision has one source"
    statement = "Returns the same decision object from chat completions as from intervene for the prior backend."
    category = "consistency"
    scope = [ref.component("manager_api")]
}

impl.Bind(ref.invariant("served_decision_has_one_source")) {
    verified_by = [impl.symbol("OpenAICompatTest::test_prior_chat_returns_the_same_decision_as_intervene", file = "models/manager/api/tests/test_openai_compat.py")]
}

ael.Invariant("unavailable_backend_refuses_instead_of_faking") {
    title = "Unavailable backend refuses instead of faking"
    statement = "Refuses free-text prompts with HTTP 400 instead of fabricating an answer the prior cannot produce."
    category = "safety"
    scope = [ref.component("manager_api")]
}

impl.Bind(ref.invariant("unavailable_backend_refuses_instead_of_faking")) {
    verified_by = [impl.symbol("OpenAICompatTest::test_prior_refuses_free_text_instead_of_faking_an_answer", file = "models/manager/api/tests/test_openai_compat.py")]
}

ael.Invariant("simulation_fails_closed_without_real_evidence") {
    title = "Simulation fails closed without real evidence"
    statement = "Reports a simulation audit as not passed whenever the real-trial source or control spread is missing."
    category = "safety"
    scope = [ref.component("manager_simulation")]
}

impl.Bind(ref.invariant("simulation_fails_closed_without_real_evidence")) {
    verified_by = [impl.symbol("test_missing_real_source_fails_closed", file = "models/manager/simulation/tests/test_variance_audit.py"), impl.symbol("test_zero_control_spread_fails_closed", file = "models/manager/simulation/tests/test_variance_audit.py")]
}

ael.Invariant("unmeasured_usage_is_never_zero") {
    title = "Unmeasured usage is never zero"
    statement = "Keeps profitability unknown, and eligibility blocked, when usage, cost or settled revenue is unmeasured."
    category = "budget"
    scope = [ref.component("ceo_economics")]
}

impl.Bind(ref.invariant("unmeasured_usage_is_never_zero")) {
    verified_by = [impl.symbol("CEOUnitEconomicsTests::test_unavailable_usage_is_not_zero_and_blocks_eligibility", file = "runtime/loop/tests/test_ceo_unit_economics.py"), impl.symbol("CEOUnitEconomicsTests::test_missing_provider_cost_keeps_profitability_unknown", file = "runtime/loop/tests/test_ceo_unit_economics.py"), impl.symbol("CEOUnitEconomicsTests::test_missing_settled_revenue_keeps_profitability_unknown", file = "runtime/loop/tests/test_ceo_unit_economics.py")]
}

# --- Behaviour ---------------------------------------------------------------

ael.Operation(ref.component("manager_ontology"), "validate_decision") {
    title = "Validate decision taxonomy"
    statement = "Validates a decision's four taxonomy fields and returns the invalid field names."
    preserves = [ref.invariant("decision_taxonomy_is_closed")]
}

impl.Bind(ref.component("manager_ontology").operation("validate_decision")) {
    code = [impl.symbol("validate_decision_taxonomy", file = "models/manager/ontology/taxonomy.py")]
}

ael.Operation(ref.component("manager_api"), "decide") {
    title = "Choose an intervention"
    statement = "Chooses one candidate intervention and returns per-candidate scores with the assigned probability."
    preserves = [ref.invariant("served_decision_has_one_source")]
}

impl.Bind(ref.component("manager_api").operation("decide")) {
    code = [impl.symbol("intervene", file = "models/manager/api/server.py"), impl.symbol("_intervene", file = "models/manager/api/server.py"), impl.symbol("ingest_decision", file = "models/manager/api/server.py")]
}

ael.Operation(ref.component("manager_simulation"), "audit_same_scale_variance") {
    title = "Audit same-scale variance"
    statement = "Compares simulated and real effect-size variability and fails closed without a real source."
    preserves = [ref.invariant("simulation_fails_closed_without_real_evidence")]
}

impl.Bind(ref.component("manager_simulation").operation("audit_same_scale_variance")) {
    code = [impl.symbol("same_scale_audit", file = "models/manager/simulation/variance_audit.py")]
}

ael.Operation(ref.component("ceo_economics"), "snapshot_unit_economics") {
    title = "Snapshot unit economics"
    statement = "Builds the CEO unit-economics snapshot from measured usage, cost, revenue and queue state."
    preserves = [ref.invariant("unmeasured_usage_is_never_zero")]
}

impl.Bind(ref.component("ceo_economics").operation("snapshot_unit_economics")) {
    code = [impl.symbol("build_snapshot", file = "lib/ceo_unit_economics.py"), impl.symbol("validate_allocation_policy", file = "lib/ceo_unit_economics.py")]
}

# --- Reasoning ---------------------------------------------------------------

ael.Decision("population_prior_serves_production") {
    title = "Population prior serves production"
    statement = "Serves the measured population prior by default because the post-trained candidate failed its uplift promotion gate."
    rationale = "The API must answer with what was actually measured on a frozen test split, not with a candidate that lost its head-to-head promotion gate (models/manager/api/README.md, models/manager/v1/README.md)."
    governs = [ref.component("manager_api")]
    rejected_alternatives = {"serve_manager_v1_as_default": "Qini 0.0026 against a random p95 of 0.0715 on the frozen uplift eval; it failed the promotion gate and is served only for measurement."}
}

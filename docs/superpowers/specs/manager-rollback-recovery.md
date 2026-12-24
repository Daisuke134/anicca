# Phase06 rollback recovery before new work

Under the owner lock, reconcile rollbacks and monitor current delivery.
Re-read the journal before preparing a new release. Any rollback without
a receipt or verified delivery must return UNKNOWN with writes unknown.
A later verified row cannot clear an earlier reservation or an unseen tail
beyond the batch limit. Never retry a rollback during this check.

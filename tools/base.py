"""The recorded base commit for the acceptance artefacts.

Fixed and explicit. Ordinary regeneration preserves it; changing it is a deliberate refresh, never a
side effect of a new commit landing. That is what stops the churn: an artefact that records HEAD has to be
re-committed every time anything lands, and its own commit moves the number it records.
"""

BASE_COMMIT = "b36e3a12d25f87a65619942394d95cef038736d5"

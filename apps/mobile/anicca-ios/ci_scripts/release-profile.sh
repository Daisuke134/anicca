# What an archive from Xcode Cloud must match. No secret: an entitlement name, two fingerprints of public values, the version.
# The two checks around the archive read this file; a value set in Xcode Cloud itself wins.
: "${ANICCA_RELEASE_VERSION:=1.15.10}"
[ -n "${ANICCA_RELEASE_ENTITLEMENT_MAP:-}" ] || ANICCA_RELEASE_ENTITLEMENT_MAP='{"entlb820c43ab7":"anicca"}'
: "${ANICCA_CLOUD_PROFILE_SHA256:=2fefb94219037b30699de3b9a70fd1a0ce71fe3a4cb0bf6447855128bff4433c}"
: "${ANICCA_RELEASE_PROFILE_SHA256:=14ac527e185e02e13f4c8044a8a7419e35ae44505fce360b4994188b0a97a9e2}"
export ANICCA_RELEASE_VERSION ANICCA_RELEASE_ENTITLEMENT_MAP ANICCA_CLOUD_PROFILE_SHA256 ANICCA_RELEASE_PROFILE_SHA256

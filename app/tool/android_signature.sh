#!/usr/bin/env bash
# Reports which key signed an Android package and, when a release key is
# configured, checks that the package is signed with that key.
#
#   tool/android_signature.sh <package.apk>
#
# Needs ANDROID_HOME (for apksigner). The check reads ANDROID_KEYSTORE_FILE,
# ANDROID_KEYSTORE_PASSWORD and ANDROID_KEY_ALIAS, the variables that
# android/app/build.gradle.kts reads; without ANDROID_KEYSTORE_FILE the script
# only reports. In a GitHub workflow the result is also written to the summary
# of the run. See docs/android-signing.md.
set -euo pipefail

apk=${1:?usage: android_signature.sh <package.apk>}
sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
[ -n "$sdk" ] || { echo "ANDROID_HOME is not set" >&2; exit 1; }
apksigner=$(ls "$sdk"/build-tools/*/apksigner 2>/dev/null | sort -V | tail -n 1)
[ -n "$apksigner" ] || { echo "apksigner not found under $sdk/build-tools" >&2; exit 1; }

sha256() {
  if command -v sha256sum >/dev/null; then sha256sum; else shasum -a 256; fi | cut -d ' ' -f 1
}

note() {
  echo "$1"
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then echo "$1" >> "$GITHUB_STEP_SUMMARY"; fi
}

# apksigner fails here if the signature of the package does not verify.
echo "apksigner: $apksigner"
certificates=$("$apksigner" verify --print-certs "$apk")

# The distinct values of one field of the signing certificates. The lines are
# "Signer #1 certificate DN: ..." up to build tools 36 and "V2 Signer:
# certificate DN: ..." (one group for each signature scheme) from 37.
field() {
  printf '%s\n' "$certificates" | sed -n "/^Source Stamp/d; s/^.*Signer.*certificate $1: //p" | sort -u
}
signed=$(field 'SHA-256 digest')
subject=$(field 'DN')
if [ "$(printf '%s\n' "$signed" | grep -c .)" != 1 ]; then
  echo "Expected one signing certificate in $apk; apksigner reports:" >&2
  printf '%s\n' "$certificates" >&2
  exit 1
fi

if [ -n "${ANDROID_KEYSTORE_FILE:-}" ]; then
  # The certificate of the configured key, as stored in the keystore (DER), and its SHA-256.
  key=$(keytool -exportcert -keystore "$ANDROID_KEYSTORE_FILE" -alias "${ANDROID_KEY_ALIAS:?}" -storepass:env ANDROID_KEYSTORE_PASSWORD | sha256)
  if [ "$signed" != "$key" ]; then
    echo "::error title=Android package::A release key is configured, but the package is signed with another key ($subject)."
    exit 1
  fi
  note "Android package: signed with the release key ($subject). SHA-256 of its certificate: $signed"
elif printf '%s' "$subject" | grep -q 'CN=Android Debug'; then
  echo "::warning title=Android package::Signed with the debug key of this build: it does not install over a package of another build."
  note "Android package: signed with the debug key of this build ($subject). SHA-256 of its certificate: $signed"
else
  note "Android package: signed with $subject. SHA-256 of its certificate: $signed"
fi

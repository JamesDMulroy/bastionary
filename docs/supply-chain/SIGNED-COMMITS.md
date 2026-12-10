`.md
# SIGNED COMMIT
A commit with a signed tag

# Signed Commit Model
A signed commit is a commit in our codebase that has been signed by our CI server.
The process of creating a signed commit is the following:

1.  Our CI server signs the commit with a gpg key.
2.  The signed commit is pushed to the repository.
3.  Our CI server updates the `sigstore` directory with the commit details, including the signature and the commit details.

## Signed Commit Model Components
The signed commit model is composed of the following components:

1.  **Commit Details**
    *   A commit ID that matches the signed commit in the repository.
2.  **GPG Signature**
    *   The gpg signature for the commit.
    *   The gpg key used to sign the commit.
3.  **Trust Model**
    *   A trust model is used to determine whether a commit is signed or not.
    *   The trust model is used to store the trust relationships between the gpg keys.
    *   The trust model is used to store the signatures and the commit details.

## CI Signing Flow
The CI signing flow is the following:

1.  The CI server signs the commit with a gpg key.
2.  The signed commit is pushed to the repository.
3.  The CI server updates the `sigstore` directory with the commit details.
4.  The trust model is updated with the new signature and the commit details.

## Signed Commit Example
The following is an example of a signed commit:

{
  "commit": "abc123",
  "signed": true,
  "gpgKey": "0x123456",
  "signature": "H4sBME4z9yUy...",
  "signatureType": "gpg",
  "trustLevel": "trusted"
}

## GPG Key Model
The gpg key model is used to store the gpg keys used to sign the commits.
The gpg key model is used to store the gpg key ID, the key type, and the key details.

## GPG Key Example
The following is an example of a gpg key:

{
  "keyId": "0x123456",
  "keyType": "secring",
  "keyDetails": {
    "keyAlgorithm": "2048/RSA",
    "keyFingerprint": "123456789"
  }
}

## Trust Model
The trust model is used to determine whether a commit is signed or not.
The trust model is used to store the trust relationships between the gpg keys.
The trust model is used to store the signatures and the commit details.

## Trust Model Example
The following is an example of a trust model:

{
  "trustLevel": "trusted",
  "signatures": [
    {
      "signed": true,
      "gpgKey": "0x123456",
      "signature": "H4sBME4z9yUy..."
    }
  ],
  "commit": "abc123"
}

## Commit Signatures
Commit signatures are used to store the signature and the commit details.
Commit signatures are used to store the gpg signature, the gpg key, and the commit details.

## Commit Signature Example
The following is an example of a commit signature:

{
  "signed": true,
  "gpgKey": "0x123456",
  "signature": "H4sBME4z9yUy...",
  "commit": "abc123"
}

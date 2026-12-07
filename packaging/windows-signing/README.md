# Windows signed portable release

This procedure creates a separate ZIP from the existing Windows release.
The original extracted folder and published release are kept as build records.

1. Obtain a publicly trusted Windows Authenticode code-signing certificate
   with an accessible private key in the current user's certificate store.
   A self-signed certificate is unsuitable for public Smart App Control trust.
2. Install Windows SDK SignTool and open a developer shell with it on PATH.
   Extract the original Windows release and run:

   ```powershell
   .\packaging\windows-signing\Sign-Portable.ps1 -PortableDirectory C:\build\SOS-Watch -Thumbprint YOUR_CERTIFICATE_THUMBPRINT -OutputZip C:\build\SOS-Watch-Windows-x64-signed.zip
   ```

3. Extract the new ZIP on a separate Windows 11 machine with Smart App
   Control enabled. Verify publisher details and run a camera smoke test.
4. Publish under a distinct GitHub release tag such as `windows-signed-v1`
   with the emitted SHA-256 hash and the original build commit in its notes.

The script preserves existing vendor signatures, signs unsigned EXE/DLL/PYD
files, and refuses to package if signature verification fails. Use a provider
that supports Windows SignTool and public trust. Microsoft Artifact Signing
uses its own SignTool provider configuration and requires separate setup.
Keep certificates, private keys, and access tokens out of the repository.

[Microsoft signing guidance](https://learn.microsoft.com/en-us/windows/win32/seccrypto/using-signtool-to-sign-a-file)

# Contributing to SOS Watch

[Bahasa Indonesia](docs/id/CONTRIBUTING.md)

Bug fixes, documentation, and reproducible evaluations are welcome.
For larger changes, open an issue to agree on scope before implementation.
Report security issues privately as described in [SECURITY.md](SECURITY.md).

## Development

- Fork the repository and create a branch from `main`.
- For Windows, install the dependencies in `requirements-ai.txt` in a
  virtual environment and follow the setup in [README.md](README.md).
- For Android, open `android/` in Android Studio. The
  [Android workflow](.github/workflows/android.yml) documents how to export
  and bundle the model before building the APK.
- Keep the change focused. Include how you tested it and what remains untested.
  For detection changes, report OS/device, camera, distance, lighting, false
  alerts and missed detections where available.
- Use consented or synthetic media. Remove identifying information,
  credentials and private camera URLs before sharing logs or examples.

Contributions are distributed under the repository's [license](LICENSE).
Review the [code of conduct](CODE_OF_CONDUCT.md) before participating.

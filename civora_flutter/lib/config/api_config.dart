import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Central place for the backend base URL.
///
/// This is intentionally NOT hardcoded to a specific machine's IP. The same
/// Python backend (server.py) serves both the Electron desktop app and this
/// Flutter app, so the URL just needs to point at wherever that backend is
/// reachable from the device:
///   - Android emulator reaching a backend on the SAME dev machine: 10.0.2.2
///   - Physical device on the same Wi-Fi as the dev machine: the machine's LAN IP
///   - Production: a real deployed backend URL (e.g. https://api.civora.in)
///
/// The value is editable from the Settings screen and persisted, so nobody
/// has to rebuild the app to point it at a different backend.
class ApiConfig {
  ApiConfig._();

  static const _storage = FlutterSecureStorage();
  static const _key = 'civora_api_base_url';

  // Sensible default for local development against the Android emulator.
  static const String defaultBaseUrl = 'http://10.0.2.2:5000/api';

  static String _cached = defaultBaseUrl;

  static String get baseUrl => _cached;

  static Future<void> load() async {
    final stored = await _storage.read(key: _key);
    if (stored != null && stored.isNotEmpty) {
      _cached = stored;
    }
  }

  static Future<void> setBaseUrl(String url) async {
    _cached = url.trim();
    await _storage.write(key: _key, value: _cached);
  }
}

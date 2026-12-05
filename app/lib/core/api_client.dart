import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import '../config/app_config.dart';
import '../config/strings.dart';
import 'error_reporter.dart';

typedef Json = Map<String, dynamic>;

/// Sunucunun döndürdüğü hata. [message] kullanıcıya gösterilir, [code] ise koşul kontrolü içindir
/// (metin değişse de kod değişmez).
class ApiError implements Exception {
  const ApiError(this.status, this.code, this.message);

  final int status;
  final String code;
  final String message;

  /// İstek sunucuya hiç ulaşmadıysa durum 0'dır.
  bool get isNetwork => status == 0;

  @override
  String toString() => message;
}

/// Bütün HTTP istekleri buradan geçer: adres, oturum anahtarı, zaman aşımı ve hata çevirisi tek yerdedir.
class ApiClient {
  ApiClient(this.baseUrl, {http.Client? client}) : _http = client ?? http.Client();

  final http.Client _http;
  String baseUrl;
  String? token;

  /// Oturum geçersizleşince (parola değişti, hesap askıya alındı) çağrılır.
  void Function()? onSignedOut;

  /// Sunucu fotoğrafı `/uploads/...` olarak döndürür; tam adrese çevrilir.
  String? photoUrl(String? path) => path == null ? null : '$baseUrl$path';

  Uri _uri(String path, [Map<String, dynamic>? query]) {
    final parameters = <String, dynamic>{};
    query?.forEach((key, value) {
      if (value == null || value == '') return;
      parameters[key] = value is List ? value.map((v) => '$v').toList() : '$value';
    });
    return Uri.parse('$baseUrl${AppConfig.apiPrefix}$path')
        .replace(queryParameters: parameters.isEmpty ? null : parameters);
  }

  Map<String, String> get _headers => {if (token != null) 'Authorization': 'Bearer $token'};

  Future<dynamic> get(String path, [Map<String, dynamic>? query]) => _send('GET', path, query: query);
  Future<dynamic> post(String path, [Object? body]) => _send('POST', path, body: body);
  Future<dynamic> put(String path, Object body) => _send('PUT', path, body: body);
  Future<dynamic> patch(String path, Object body) => _send('PATCH', path, body: body);
  Future<dynamic> delete(String path) => _send('DELETE', path);

  Future<dynamic> upload(String path, String field, Uint8List bytes) {
    final request = http.MultipartRequest('POST', _uri(path))
      ..headers.addAll(_headers)
      ..files.add(http.MultipartFile.fromBytes(field, bytes, filename: 'photo', contentType: MediaType('image', 'jpeg')));
    return _run(request);
  }

  Future<dynamic> _send(String method, String path, {Map<String, dynamic>? query, Object? body}) {
    final request = http.Request(method, _uri(path, query))..headers.addAll(_headers);
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    return _run(request);
  }

  Future<dynamic> _run(http.BaseRequest request) async {
    final http.Response response;
    try {
      response = await http.Response.fromStream(await _http.send(request).timeout(AppConfig.requestTimeout));
    } on Exception catch (error) {
      ErrorReporter.network(request.url, error);
      throw const ApiError(0, 'network', S.networkError);
    }
    final text = utf8.decode(response.bodyBytes, allowMalformed: true);
    if (response.statusCode < 400) return text.isEmpty ? null : jsonDecode(text);
    final error = _error(response.statusCode, text);
    if (response.statusCode == 401 && token != null || error.code == 'auth.account_suspended') onSignedOut?.call();
    throw error;
  }

  /// Sunucu hatası `{"detail": ..., "code": ...}`; girdi biçim hatasında `detail` bir listedir.
  ApiError _error(int status, String text) {
    try {
      final body = jsonDecode(text) as Json;
      final detail = body['detail'];
      final message = detail is String ? detail : S.unknownError;
      return ApiError(status, body['code'] as String? ?? 'unknown', message);
    } on Object {
      return ApiError(status, 'unknown', S.unknownError);
    }
  }
}

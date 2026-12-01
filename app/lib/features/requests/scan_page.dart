import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../../config/strings.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';

/// Kamerayı açar, okunan ilk QR metnini döndürür.
Future<String?> scanCode(BuildContext context) => Navigator.of(context, rootNavigator: true)
    .push<String>(MaterialPageRoute(fullscreenDialog: true, builder: (_) => const _ScanPage()));

class _ScanPage extends StatefulWidget {
  const _ScanPage();

  @override
  State<_ScanPage> createState() => _ScanPageState();
}

class _ScanPageState extends State<_ScanPage> {
  final _controller = MobileScannerController(formats: const [BarcodeFormat.qrCode]);
  bool _done = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _onDetect(BarcodeCapture capture) {
    final code = capture.barcodes.firstOrNull?.rawValue;
    // Kamera aynı kodu saniyede birçok kez bildirir; yalnız ilki alınır.
    if (_done || code == null) return;
    _done = true;
    Navigator.pop(context, code);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text(S.scan)),
        body: Stack(
          fit: StackFit.expand,
          children: [
            MobileScanner(
              controller: _controller,
              onDetect: _onDetect,
              errorBuilder: (_, _) => const Center(
                child: EmptyState(icon: Icons.no_photography_outlined, title: S.cameraOff),
              ),
            ),
            IgnorePointer(
              child: Center(
                child: Container(
                  width: 250,
                  height: 250,
                  decoration: BoxDecoration(
                    border: Border.all(color: Brand.orange, width: 4),
                    borderRadius: BorderRadius.circular(24),
                  ),
                ),
              ),
            ),
            const Align(
              alignment: Alignment.bottomCenter,
              child: Padding(
                padding: EdgeInsets.all(32),
                child: Card(
                  child: Padding(padding: EdgeInsets.all(16), child: Text(S.scanHint, textAlign: TextAlign.center)),
                ),
              ),
            ),
          ],
        ),
      );
}

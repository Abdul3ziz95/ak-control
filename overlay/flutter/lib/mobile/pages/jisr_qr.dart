import 'dart:async';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../common.dart';
import '../../consts.dart';
import '../../models/platform_model.dart';
import 'scan_page.dart';

const _kQrPrefix = 'jisr://connect/';

/// Returns the device ID held by a Jisr QR code, or null for any other code.
String? jisrIdFromQr(String data) {
  if (!data.startsWith(_kQrPrefix)) return null;
  final id = data.substring(_kQrPrefix.length).trim();
  return RegExp(r'^[A-Za-z0-9_\-]{6,32}$').hasMatch(id) ? id : null;
}

String jisrText(String ar, String en) =>
    bind.mainGetLocalOption(key: kCommConfKeyLang) == 'en' ? en : ar;

Future<void> _shareQr(String id) async {
  const size = 800.0, margin = 60.0;
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  canvas.drawRect(const Rect.fromLTWH(0, 0, size, size),
      Paint()..color = Colors.white);
  canvas.translate(margin, margin);
  QrPainter(data: '$_kQrPrefix$id', version: QrVersions.auto, gapless: true)
      .paint(canvas, const Size(size - 2 * margin, size - 2 * margin));
  final image =
      await recorder.endRecording().toImage(size.toInt(), size.toInt());
  final png = await image.toByteData(format: ui.ImageByteFormat.png);
  if (png == null) return;
  await gFFI.invokeMethod('jisr_share_qr', png.buffer.asUint8List());
}

void _showQr(BuildContext context, String id) {
  showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28))),
    builder: (context) => SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(children: [
          Text(jisrText('امسح الرمز للاتصال بهذا الجهاز',
              'Scan to connect to this device')),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
                color: Colors.white, borderRadius: BorderRadius.circular(20)),
            child: QrImageView(data: '$_kQrPrefix$id', size: 230),
          ),
          const SizedBox(height: 12),
          Text(id,
              textDirection: TextDirection.ltr,
              style:
                  const TextStyle(fontSize: 26, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              icon: const Icon(Icons.share),
              label: Text(jisrText('مشاركة الباركود', 'Share QR code')),
              onPressed: () => _shareQr(id),
            ),
          ),
        ]),
      ),
    ),
  );
}

/// "My device" card at the top of the connection page.
class JisrDeviceCard extends StatefulWidget {
  const JisrDeviceCard({Key? key}) : super(key: key);

  @override
  State<JisrDeviceCard> createState() => _JisrDeviceCardState();
}

class _JisrDeviceCardState extends State<JisrDeviceCard> {
  String _id = '';
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 3), (_) => _load());
  }

  Future<void> _load() async {
    final id = (await bind.mainGetMyId()).replaceAll(' ', '');
    if (mounted && id != _id) setState(() => _id = id);
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Widget _action(IconData icon, String label, VoidCallback? onTap) => Expanded(
        child: TextButton(
          onPressed: onTap,
          style: TextButton.styleFrom(
              foregroundColor: Colors.white,
              disabledForegroundColor: Colors.white54,
              padding: const EdgeInsets.symmetric(vertical: 8)),
          child: Column(children: [
            Icon(icon),
            const SizedBox(height: 4),
            Text(label, style: const TextStyle(fontSize: 12)),
          ]),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final ready = _id.isNotEmpty;
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 8, horizontal: 2),
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
            colors: [Color(0xFF4F46E5), Color(0xFF7C3AED)]),
        borderRadius: BorderRadius.circular(22),
      ),
      child: Column(children: [
        Text(jisrText('معرّف جهازي', 'My device ID'),
            style: const TextStyle(color: Colors.white70)),
        InkWell(
          onTap: ready
              ? () {
                  Clipboard.setData(ClipboardData(text: _id));
                  showToast(translate('Copied'));
                }
              : null,
          child: Text(ready ? _id : '…',
              textDirection: TextDirection.ltr,
              style: const TextStyle(
                  color: Colors.white,
                  fontSize: 28,
                  fontWeight: FontWeight.bold)),
        ),
        Row(children: [
          _action(Icons.qr_code_2, jisrText('باركودي', 'My QR'),
              ready ? () => _showQr(context, _id) : null),
          _action(Icons.share, jisrText('مشاركة', 'Share'),
              ready ? () => _shareQr(_id) : null),
          _action(
              Icons.qr_code_scanner,
              jisrText('مسح للاتصال', 'Scan'),
              () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => ScanPage()))),
        ]),
      ]),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/account.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import 'address_form.dart';

class AddressesPage extends StatelessWidget {
  const AddressesPage({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    Future<void> edit([Address? address]) async {
      if (await showAddressForm(context, address: address) != null) state.touch();
    }

    return Scaffold(
      appBar: AppBar(title: const Text(S.addresses)),
      body: Loader<List<Address>>(
        load: state.accounts.addresses,
        builder: (context, items, reload) => PageBody(
          width: AppConfig.formWidth,
          onRefresh: reload,
          children: [
            if (items.isEmpty)
              EmptyState(
                icon: Icons.place_outlined,
                title: S.noAddresses,
                text: S.addressPrivacy,
                action: S.newAddress,
                onAction: edit,
              )
            else ...[
              for (final a in items)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Card(
                    child: ListTile(
                      onTap: () => edit(a),
                      leading: Icon(
                        a.isDefault ? Icons.home_rounded : Icons.place_outlined,
                        color: context.tones.give,
                      ),
                      title: Text(a.title),
                      subtitle: Text([a.neighborhood, a.line, a.summary].whereType<String>().join(' · ')),
                      trailing: IconButton(
                        tooltip: S.delete,
                        icon: const Icon(Icons.delete_outline_rounded),
                        onPressed: () async {
                          final yes = await confirm(context, title: S.delete, text: S.addressDeleteAsk);
                          if (!yes || !context.mounted) return;
                          await attempt(context, () async {
                            await state.accounts.deleteAddress(a.id);
                            state.touch();
                          });
                        },
                      ),
                    ),
                  ),
                ),
              const SizedBox(height: 8),
              OutlinedButton.icon(
                onPressed: edit,
                icon: const Icon(Icons.add_rounded),
                label: const Text(S.newAddress),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

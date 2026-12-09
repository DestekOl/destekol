import 'package:flutter/material.dart';

import '../../config/strings.dart';
import 'catalog_tabs.dart';
import 'limits_tab.dart';
import 'moderation_tabs.dart';
import 'overview_tab.dart';

/// Yönetim: her sekme kendi verisini yükler.
class AdminPage extends StatelessWidget {
  const AdminPage({super.key});

  static const _tabs = [
    (S.adminOverview, OverviewTab()),
    (S.adminListings, ListingQueueTab()),
    (S.adminIdentity, IdentityQueueTab()),
    (S.adminReports, ReportsTab()),
    (S.adminUsers, UsersTab()),
    (S.adminCategories, CategoriesTab()),
    (S.adminPoints, SafePointsTab()),
    (S.adminLimits, LimitsTab()),
    (S.adminAudit, AuditTab()),
  ];

  @override
  Widget build(BuildContext context) => DefaultTabController(
        length: _tabs.length,
        child: Scaffold(
          appBar: AppBar(
            title: const Text(S.navAdmin),
            bottom: TabBar(
              isScrollable: true,
              tabAlignment: TabAlignment.start,
              tabs: [for (final (label, _) in _tabs) Tab(text: label)],
            ),
          ),
          body: TabBarView(children: [for (final (_, page) in _tabs) page]),
        ),
      );
}

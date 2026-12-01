import 'package:flutter/material.dart';

/// Sunucudaki simge adlarının (kategori, rozet, güvenli nokta) yazı tipi simgesine karşılığı.
const _icons = <String, IconData>{
  'utensils': Icons.restaurant_rounded,
  'shirt': Icons.checkroom_rounded,
  'laptop': Icons.laptop_mac_rounded,
  'sofa': Icons.chair_rounded,
  'book': Icons.menu_book_rounded,
  'box': Icons.inventory_2_rounded,
  'footprints': Icons.directions_walk_rounded,
  'hand-heart': Icons.volunteer_activism_rounded,
  'medal': Icons.military_tech_rounded,
  'star': Icons.star_rounded,
  'fingerprint': Icons.fingerprint_rounded,
  'graduation': Icons.school_rounded,
  'sprout': Icons.eco_rounded,
  'toy': Icons.toys_rounded,
  'medical': Icons.medical_services_rounded,
  'pet': Icons.pets_rounded,
  'POLICE': Icons.local_police_rounded,
  'MUNICIPALITY': Icons.account_balance_rounded,
  'CAMPUS': Icons.school_rounded,
  'MALL': Icons.storefront_rounded,
  'PTT': Icons.local_post_office_rounded,
  'OTHER': Icons.place_rounded,
};

IconData iconFor(String? name) => _icons[name] ?? Icons.inventory_2_rounded;

/// Yönetici kategori formunda seçilebilen simgeler.
const categoryIcons = ['utensils', 'shirt', 'laptop', 'sofa', 'book', 'box', 'toy', 'medical', 'pet', 'sprout'];

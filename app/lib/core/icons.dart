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
  // Yönetici kategori seçicisi için eklenen simgeler (yalnızca yeni adlar; mevcut adlar korunur).
  'sports': Icons.sports_soccer_rounded,
  'stationery': Icons.edit_rounded,
  'kitchen': Icons.kitchen_rounded,
  'cleaning': Icons.cleaning_services_rounded,
  'tools': Icons.build_rounded,
  'music': Icons.music_note_rounded,
  'flower': Icons.local_florist_rounded,
  'bag': Icons.shopping_bag_rounded,
  'phone': Icons.smartphone_rounded,
  'bed': Icons.bed_rounded,
  'heart': Icons.favorite_rounded,
  'gift': Icons.card_giftcard_rounded,
  'car': Icons.directions_car_rounded,
  'baby': Icons.child_care_rounded,
  'wheelchair': Icons.accessible_rounded,
  'bike': Icons.pedal_bike_rounded,
  'tv': Icons.tv_rounded,
  'camera': Icons.photo_camera_rounded,
  'game': Icons.sports_esports_rounded,
  'palette': Icons.palette_rounded,
  'POLICE': Icons.local_police_rounded,
  'MUNICIPALITY': Icons.account_balance_rounded,
  'CAMPUS': Icons.school_rounded,
  'MALL': Icons.storefront_rounded,
  'PTT': Icons.local_post_office_rounded,
  'OTHER': Icons.place_rounded,
};

IconData iconFor(String? name) => _icons[name] ?? Icons.inventory_2_rounded;

/// Yönetici kategori formunda seçilebilen simgeler.
const categoryIcons = [
  'utensils', 'shirt', 'laptop', 'sofa', 'book', 'box', 'toy', 'medical', 'pet', 'sprout',
  'footprints', 'baby', 'sports', 'stationery', 'kitchen', 'cleaning', 'tools', 'music', 'flower', 'bag',
  'phone', 'tv', 'camera', 'game', 'palette', 'bed', 'heart', 'gift', 'car', 'bike', 'wheelchair',
];

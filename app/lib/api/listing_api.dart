import 'dart:typed_data';

import '../core/api_client.dart';
import '../models/listing.dart';

/// İlan, etiket ve kota uçları.
class ListingApi {
  const ListingApi(this._c);
  final ApiClient _c;

  Future<ListingPage> search(ListingFilter filter, {required int limit, int offset = 0, int? ownerId}) async =>
      ListingPage(await _c.get('/listings', {...filter.query, 'owner_id': ownerId, 'limit': limit, 'offset': offset}) as Json);
  Future<Listing> get(int id) async => Listing(await _c.get('/listings/$id') as Json);
  Future<List<Listing>> mine() async => [for (final l in await _c.get('/listings/mine') as List) Listing(l as Json)];
  Future<Listing> create(Json data) async => Listing(await _c.post('/listings', data) as Json);
  Future<Listing> update(int id, Json data) async => Listing(await _c.patch('/listings/$id', data) as Json);
  Future<Listing> close(int id) async => Listing(await _c.post('/listings/$id/close') as Json);
  Future<Listing> uploadPhoto(int id, Uint8List bytes) async =>
      Listing(await _c.upload('/listings/$id/photo', 'photo', bytes) as Json);
  Future<List<Tag>> popularTags(String? category) async =>
      [for (final t in await _c.get('/tags', {'category': category}) as List) Tag.of(t as Json)];
  Future<QuotaState> quota() async => QuotaState(await _c.get('/quota') as Json);
}

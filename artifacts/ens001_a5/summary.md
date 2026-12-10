# ENS001 Final Correction A5: Uydu teslimat miktarı ve zaman kayıtları

## Ne değişti

### `proposed_method/route_validation.py`

**Yeni kayıt türleri**
- `SatelliteDelivery`: bir kamyon teslimatı. Alanlar: uydu, kamyon (1 tabanlı), depo, seferdeki ziyaret sırası, varış, hazır zamanı (varış + uydu servis süresi), miktar.
- `SatelliteWithdrawal`: bir drone'un uydudan teslimat yüküyle çıkışı. Alanlar: uydu, drone, kalkış, miktar (L_0).

**`ValidationReport` alanları**
- `satellite_deliveries` ve `satellite_withdrawals` eklendi. Uydu başına, zaman sırasında tutulur. Varsayılan değerleri boş olduğu için eski kurulumlar bozulmaz.
- `satellite_timeline(s)` eklendi: olayları zaman sırasıyla ve kümülatif teslim/çekiş miktarlarıyla verir.

**`metrics` alanları**
- Yeni: `satellite_delivered` (toplam), `satellite_delivery_events`, `satellite_supply_shortfalls`.
- `satellite_ready` (min r) aynen duruyor.

**Fonksiyonlar**
- `_truck_schedule`: her teslimat olayını da döndürüyor.
- `satellite_records(rep)`: CSV için düz satırlar üretiyor.
- `describe_report`: uydu teslimat ve çekiş satırlarını basıyor.

**Senkronizasyon ve fizibilite değişmedi**
- Drone'lar hâlâ uydunun en erken hazır zamanını (min r) bekliyor.
- Yeni violation kodu yok. `model_feasible` ve `violations` aynı.
- `satellite_supply_shortfalls` yalnızca bilgi amaçlı (DÖNÜLECEK!!). Bir drone kalkarken o ana kadar hazır olan teslimatların o ana kadarki çekişleri karşılamadığı kalkışları sayar.

### `proposed_method/benchmark.py`
- `RunRecord`'a üç alan eklendi:
  - `rep_satellite_events`: temsilci çözümün uydu olayları, JSON.
  - `rep_satellite_delivery_events`
  - `rep_satellite_supply_shortfalls`
- `write_results` artık `satellite_events.csv` dosyasını da yazıyor.

### Testler
- `proposed_method/tests/test_satellite_records.py`: 6 test.

## Önce ve sonra

| | Uydu başına tutulan |
|---|---|
| Önce | Yalnızca min(r) (`satellite_ready`) ve sum(q) (iç `delivered`, rapora girmiyordu) |
| Sonra | Ek olarak her kamyon teslimatı (kamyon, depo, ziyaret, varış, hazır, miktar) ve her drone çekişi, zaman sırasıyla |

Fizibilite ve doğrulama kararları aynı.

## Doğrulama (24 koşu)

Ayar: 15 ve 30 müşteri, seed 1–3, iki varyant, `rules_off` ve `A1A2A3`; K=5, depth 2, bütçe 500, `both`. Sonuçlar `validation_table.md` / `validation.json` dosyalarında.

- **min(r) / sum(q) tutarlılığı:** Havuzdaki her çözümde kayıtlardan hesaplanan min(r) `satellite_ready` ile, toplam da `satellite_delivered` ile birebir aynı.
- **A4 ile karşılaştırma:** HV, min FC, min OC, |f_both|, havuz both / yalnız-evaluator sayıları ve temsilci türü A4 koşularıyla aynı (`same_as_a4` = evet).
- **Çoklu teslimat görülmedi:** Bu örneklerde her havuz çözümünde tek kamyon seferi ve uydu başına tek teslimat var.
  - Bu yüzden çok teslimatlı uydu ve kısa kalma sayısı gerçek koşularda 0.
  - Farklı zamanlı çoklu teslimat yalnızca birim testteki senaryoda görülüyor (`examples.md` §2).

## Dosyalar

| Dosya | İçerik |
|---|---|
| `rules_off/`, `A1A2A3/` | runs.csv, runs.json (yeni `rep_satellite_*` alanlarıyla), `satellite_events.csv` |
| `pool_satellites.csv` | Havuzdaki her çözüm: kamyon sayısı, teslimat olayı sayısı, çok teslimatlı uydu, kısa kalma, satellite_ready / satellite_delivered |
| `validation_table.md`, `validation.json` | Koşu düzeyi doğrulama |
| `examples.md` | Gerçek koşudan bir temsilci ve iki kamyonlu test senaryosunun zaman–miktar kayıtları |
| `pytest_all.txt` | Tam test sonucu |

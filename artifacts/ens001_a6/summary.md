# ENS001 Final Correction A6: Ortak evaluator / doğrulama önbelleği

## Ayar

- Örnekler: 15 ve 30 müşteri, seed 1–3.
- Varyantlar: DSDE + EGECS ve Proposed Method.
- Kurallar: `rules_off` ve `A1A2A3`.
- Arama: K=5, depth 2, bütçe 500. Pareto-ES hedefi 3, fizibilite `both`, θ=5.
- DSDE başlangıç havuzu üç modda da aynı:
  - **A5:** önceki commit'in kodu (`a1b69d9`), ayrı bir git worktree'de koşuldu.
  - **A6 kapalı:** `shared_cache=False`.
  - **A6 açık:** varsayılan.

## Ne değişti

**Yeni modül `proposed_method/eval_cache.py`**
- `SharedEvaluationCache` sınıfı eklendi.
- `context_key(inst, theta, t1_row_fix, windows)` önbellek anahtarı şunları kapsıyor:
  - Örnek adı ve tüm örnek verisinin SHA-1 özeti: boyutlar, koordinatlar, talep, tipler, pencereler, servis süreleri, mesafe/zaman matrisleri, filo, E, V.
  - θ ve t1_row_fix.
  - Zaman pencerelerinin özeti.
  - Doğrulayıcı etiketi.
- Bağlam içindeki anahtarlar:
  - Değerlendirme: route2.
  - Doğrulama: kamyon rotaları, drone sortileri ve kaynak Evaluation. validate_solution'ın okuduğu her şey bunlar.

**`ejection_chain.RouteEvaluator`**
- `shared=` parametresi eklendi.
- `validate(snap, ev)` yöntemi eklendi; `cache_stats()` sayaçları veriyor.
- `calls` anlamını koruyor: bu evaluator'ın ihtiyaç duyduğu farklı rotalar. Bu sayaç önbellekten bağımsız.
- Yeni sayaçlar:
  - `computed` (gerçekten çalıştırılan) + `shared_hits` (önbellekten gelen) = `calls`.
  - Doğrulamada `validations_computed` ve `validation_hits`.

**`ChainSearch`**
- Aday doğrulaması (`emit`) ve seed doğrulaması (`base_report`, `result`) evaluator önbelleğinden geliyor.
- Seed doğrulaması artık aynı koşu içinde tekrar hesaplanmıyor.

**`hybrid.run_hybrid`**
- `shared_cache=` parametresi eklendi.
- `local_metrics["cache"]` DSDE havuzu (`dsde_*`) ve yerel arama (`local_*`) için ayrı sayaçlar veriyor.
- `_dsde_entries_cached` doğrulamayı önbellekten alıyor.

**`benchmark`**
- `BenchmarkConfig.shared_cache = True` eklendi: tüm koşular tek önbelleği paylaşıyor; bağlam anahtarı örnekleri ve ayarları ayırıyor.
- Taban havuzu artık her zaman RouteEvaluator üzerinden hesaplanıyor; değerler `reevaluate_routes` ile aynı.
- `RunRecord`'a yeni alanlar eklendi: `computed_evaluator_calls`, `shared_cache_hits`, `validations`, `validations_computed`, `validation_cache_hits`.

## Önce ve sonra

| | Önce (A5) | Sonra (A6) |
|---|---|---|
| Önbellek ömrü | Her `run_hybrid` kendi evaluator'ını kuruyordu | Önbellek ortak |
| DSDE havuzu | Seed başına 1 + varyant sayısı kez değerlendirilip doğrulanıyordu | Bir kez |
| Ortak yerel adaylar (EGECS ve PM) | Her varyantta yeniden hesaplanıyordu | Bir kez |
| Seed doğrulaması | Aramada bir kez daha hesaplanıyordu | Tekrar yok |

## Değişmeyenler

- Arama bütçesi `len(moves)` ile sayılıyor, evaluator çağrısıyla değil. Bu yüzden arama kararları önbellekten etkilenmiyor.
- `local_evaluations`, `actual_evaluator_calls`, `total_evaluations` ve tüm A1–A5 sayaçları aynı değerleri veriyor.
- `seen` içindeki rotalar evaluator'a ve önbelleğe hiç ulaşmıyor.

## Sonuçlar (24 koşu, `comparison_table.md` / `comparison.json`)

**Sonuç alanları A5 ile birebir aynı**
- Zaman ve yeni önbellek alanları dışındaki tüm alanlar aynı: HV, FC, OC, Pareto noktaları, havuz, fizibilite sayıları, temsilci, A1–A5 kural sayaçları, uydu kayıtları, durma nedeni.
- A6 açık ve kapalı modlar da birbirinin aynısı.

**Gerçek evaluator çağrısı (EGECS ve PM satırları toplamı)**

| Kurallar | A5 (gerekli) | A6 |
|---|---|---|
| rules_off | 30587 | 13500 |
| A1A2A3 | 30589 | 13500 |

- Azalma yaklaşık %56. Doğrulamada da aynı azalma var.
- Proposed Method satırlarında gerçek çağrı 0: tüm adaylar aynı seed'de daha önce koşan DSDE + EGECS'ten geliyor.

**Benchmark duvar süresi (DSDE koşusu hariç)**

| Kurallar | A5 | A6 kapalı | A6 açık | Azalma |
|---|---|---|---|---|
| rules_off | 11.9 s | 12.0 s | 8.7 s | %27 |
| A1A2A3 | 13.5 s | 13.6 s | 10.0 s | %26 |

- Kalan süre Pareto/ES, aday üretimi ve kayıt işleri.

## Not

- Seed başına taban havuzunun ilk hesaplaması `run_seed` içinde yapılıyor ve varyant satırlarında görünmüyor. A5'te bu hesap her varyantta bir kez daha yapılıyordu.
- A5'in doğrulama sayısı için A6 kapalı modu kullanıldı. Bu mod yalnızca çalışma içi tekrarları (seed doğrulaması) atlar; A5 bunları da hesaplıyordu.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `comparison_table.md`, `comparison.json` | Koşu düzeyi değerlendirme sayıları, süreler ve sonuç eşitliği |
| `a6_a5.json`, `a6_off.json`, `a6_on.json` | Üç modun ham kayıtları |
| `rules_off/`, `A1A2A3/` | A6 açık modun runs.csv, runs.json, summary.md ve satellite_events.csv dosyaları |
| `pytest_all.txt` | Tam test sonucu |

# Neden Only Change?

12 Aralık 2026 tarihinde GitHub'daki açık kataloglarda, küçük bir değişikliğin birden çok dosyada doğru yapıldığını kanıtlayan araçları aradım. En belirgin fırsat, bir rapordaki tarihi değiştirirken slayt notunu atlayan ya da hesap tablosundaki ücreti de değiştiren bir düzenlemeyi yakalamaktı.

## Hangi veriyi taradım?

Katalogları çalıştırmadan indirdim. Yerel dosyaların Git nesne özetlerini sabitlenen GitHub sürümleriyle karşılaştırdım. Tarihler katalogları içeren depo sürümlerine aittir.

| Kaynak ve sabit sürüm | Katalog dosyası | Tarih | Kayıt |
|---|---|---|---:|
| [ClaudSkills Open Catalog](https://github.com/claudskills/catalog-public/tree/34a2bb28b3358f2e755c3df4d170a2448a3d0b1f) | skills.csv | 11 Ağustos 2026 | 179.054 |
| [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills/tree/73a0b07d7b048b69e27705f4c619abbd3b17fcb0) | skills_index.json | 11 Aralık 2026 | 3.434 |
| [Skill Atlas](https://github.com/wanikua/agent-skills-index/tree/b9c2e0b0f4ec1f02c4aaf9eab406803db7c08f8d) | index/skills.json | 28 Eylül 2026 | 2.336 |
| [Agent Skill Observatory](https://github.com/imMamdouhaboammar/agent-skill-observatory/tree/75abe6881782666b2883d4630d14c6a5c7375858) | data/catalog.json | 30 Ekim 2026 | 943 |

Toplam 185.767 kayıt. Karşılaştırma anahtarı için adı ve açıklamayı birleştirip büyük küçük harf ve boşluk farklarını kaldırdım. Adı eksik kayıtlarda sırasıyla kimlik ve kısa ad alanlarına baktım. 181.376 farklı anahtar kaldı. Aynı çalışmanın farklı açıklamalara sahip kopyaları kalmış olabilir. En büyük kaynağın ağustos anlık görüntüsü ağırlıkta.

Ayrıca [Anthropic](https://github.com/anthropics/skills), [Anthropic Knowledge Work](https://github.com/anthropics/knowledge-work-plugins), [OpenAI Skills](https://github.com/openai/skills), [OpenAI Plugins](https://github.com/openai/plugins), [Google](https://github.com/google/skills), [Gemini](https://github.com/google-gemini/gemini-skills), [Stitch](https://github.com/google-labs-code/stitch-skills), [Microsoft](https://github.com/microsoft/skills), [Vercel](https://github.com/vercel-labs/agent-skills) ve [Superpowers](https://github.com/obra/superpowers) depolarında 1.371 SKILL.md yolunu adlarına göre taradım. Bu sayıyı toplam kayıtlara eklemedim.

## Neyi aradım?

Ad ve açıklamada aşağıdaki iki düzenli ifade grubunu Python ile uyguladım. Birinci gruba 198 kayıt uydu. İkinci grupta iki koşulu birden sağlayan 25 kayıt buldum. İlk gruptakilerden hiçbiri DOCX, PPTX ve XLSX sözcüklerinin üçünü de anmıyordu.

```python
import re
scope = r"(scope (creep|drift)|out.of.scope|unauthori.ed (changes|edits)|unintended (chang|edit|modif)|unrequested change|unexpected edits|only (the )?(requested|intended) (changes|edits)|unrelated (changes|edits))"
office_diff = r"^(?=.*\b(docx|pptx|xlsx|word documents?|spreadsheets?)\b)(?=.*\b(diff|diffing|unintended|out.of.scope|comparing versions|compare versions|exact replacement|redline|redlining)\b)"
# rows, yukarıdaki dört kaynağın satırlarıdır.
keys = set()
for r in rows:
    name = r.get("name") or r.get("id") or r.get("slug") or ""
    keys.add(" ".join((name + " " + (r.get("description") or "")).casefold().split()))
a = [k for k in keys if re.search(scope, k)]
b = [k for k in keys if re.search(office_diff, k)]
print(len(keys), len(a), len(b), sum(all(t in k for t in ("docx","pptx","xlsx")) for k in a))
```

Arama İngilizce terimler ağırlıklı. Kısa açıklamalar, farklı diller ve eş anlamlılar eşleşmeleri kaçırabilir. Her kaydın kaynak kodunu incelemedim. GitHub'ın tamamı veya dünyada benzeri bulunmadığı konusunda sonuç çıkarılamaz.

## En yakın örnekler

- [drift-check](https://github.com/alizaouane/dev-agent/blob/main/skills/drift-check/SKILL.md) uygulama sonrası kod farkını tanımlanan kapsamla karşılaştırıyor.
- [spec-diff](https://github.com/Xindaan/claude-skills/blob/main/skills/spec-diff/SKILL.md) teknik şartnamelerin sürümleri arasındaki farkları raporluyor.
- [Deck & Report QC](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/deck-report-qc/SKILL.md) yatırım raporlarını ve sunumları ilk kontrolden geçiriyor.

Only Change kullanıcının izin verdiği metin değişikliklerinden beklenen sürümü bellekte kuruyor. İlk ve son dosya arasındaki bütün farkları kullanıcıya bırakmak yerine beklenen ile son sürüm arasındaki sapmaları gösteriyor. Özellikle düz metin, kod ve Office dosyaları aynı klasördeyken bu kullanışlı. Başka projelerden skill kodu veya talimatı alınmadı.

Katalog verileri pakete dahil edilmedi. [ClaudSkills](https://github.com/claudskills/catalog-public) kataloğu CC BY 4.0 ile yayımlanıyor. Bu notta yalnızca toplu sayılar ile tarama yöntemi bulunuyor.

# Only Change

[Skill paketini indir](https://github.com/cxkki/only-change/releases/latest/download/only-change.zip) · [ChatGPT için Türkçe talimat](ChatGPT-TR.txt) · [Örnek dosyalar](ornek/)

“Sadece son başvuru tarihini değiştir” dediğinde, yeni sürümde hem unutulan eski tarihleri hem istemediğin ek değişiklikleri bulur. Türkçe veya İngilizce kullanabilirsin. Karşılaştırma aracı dosyalarını değiştirmez. İnternete bağlanmaz ve ek Python paketi istemez.

## Hemen dene

[Örnek klasöründeki](ornek/) iki sürümü açabilen bir asistana şu mesajı gönder.

> Only Change ile ornek/ilk ve ornek/son klasörlerini karşılaştır. Yalnızca son başvuru tarihi 14 Aralık’tan 19 Aralık’a alınacaktı. Bir şey unutulmuş ya da fazladan değiştirilmiş mi? Dosyalara dokunma.

Doğru sonuçta beş hedefin dördü güncellenmiş olmalı. İlk slaydın konuşmacı notunda 14 Aralık kalmış. Excel'de `Plan!B2` hücresi de 950'den 1250'ye çıkmış. İlk toplantının 14 Aralık'ta kalması doğru.

## Nerede kullanılır?

| Ortam | Kullanım |
|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `only-change` klasörünü `~/.claude/skills/` içine koy. Yeni sohbette `/only-change` yaz. |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | Kişisel dizin `~/.agents/skills/`. Yeni sohbette `$only-change` yaz. |
| [Google Antigravity](https://antigravity.google/docs/skills/) | Kişisel dizin `~/.gemini/config/skills/`. Yeni sohbette `/only-change` yaz. Codex ve Antigravity için tek bir projedeki `.agents/skills/` de kullanılabilir. |
| [Claude web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | Kod yürütme ve dosya oluşturma açıkken Skills veya Plugins bölümünden [skill paketini](only-change.zip) yükle. |
| [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) | Hesabında Skills → Add → Upload from your computer varsa skill paketini seç. Kullanılabilirlik hesaba ve çalışma alanı ayarlarına bağlı. |
| [ChatGPT Projeleri](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) | Skills menüsü yoksa [Türkçe talimatı](ChatGPT-TR.txt) proje talimatlarına veya sohbetin başına yapıştır. İki sürümü de ver. Bu metin Python aracını kurmaz. Dosya erişimi ve aracın çalışması ayrı konulardır. |

Klasörü açtığında doğrudan `only-change/SKILL.md` görünmeli. Aynı ortama ikinci kez kopyalamana gerek yok. Web uygulamaları, bilgisayarındaki klasörleri yüklemediğin veya erişim vermediğin sürece göremez.

## Terminalden çalıştırma

Python 3.9 veya üzeriyle bu klasörde çalıştır.

```sh
python -B only-change/scripts/verify.py ornek/ilk ornek/son --replace "Son başvuru 14 Aralık" "Son başvuru 19 Aralık" --preview
```

Bu örnekte iki kasıtlı fark olduğu için çıkış kodu 1 gelir. 0 incelenen içeriğin eşleştiğini, 2 denetimin tamamlanamadığını belirtir. `--preview` kısa metin alıntılarını gösterir. Hassas içerikte bu seçeneği kullanma. Birden çok değişikliği dosya, slayt veya hücreyle sınırlamak için [JSON örneğine](only-change/SKILL.md) bak.

Düz metinde boşluklar ve satır sonları dahil tam karşılaştırma yapılır. Word ve PowerPoint'te çıkarılan metin, Excel'de ham değerler ve formül metni karşılaştırılır. Görsel düzen, resimler, bağlantı hedefleri, hücre veri tipi ve formüllerin hesaplanmış sonucu ayrı kontrol gerektirir. PDF metni doğrudan desteklenmez. Klasördeki diğer ikili dosyaların bayt farkı görülebilir. Dosya başına sınır 32 MiB. Sembolik bağlantılar izlenmez.

## Test ve araştırma

`python -B -m unittest discover -s tests -v` ile denetimleri çalıştırabilirsin. Gerçek dosya üretip okuyan üç ek test için python-docx, python-pptx ve openpyxl gerekir. Bunlar olmadan da skill ve paketle gelen örnek çalışır.

[Araştırma notu](ARASTIRMA.md) katalog sürümlerini, tarama yöntemini ve yakın örnekleri içerir.

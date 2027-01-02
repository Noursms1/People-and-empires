# حكم بلاك بوكس على نشرة واحدة

**النشرة:** `nashra-mmr-t6` · التكة 6 · لقطة `c686f42d391877eb` · التزام اللعبة `b1f32f4` · البيانات `dummy`.

## إيه اللي اتحكم بالظبط

**الحكم ده اتطبق بسكربت `tools/blackbox_newsletter_judge.py` بقواعد بلاك بوكس — `blackbox.provenance` و`docs/CLAIMS-VIEW.md` القسم ٣ — ومش بمحرك بلاك بوكس نفسه.** محرك بلاك بوكس بيقرا شجرة كود، والنشرة دي بيانات. اللي اتنفذ هنا حكم بلاك بوكس، مش ماسحه.

## نسخة القواعد: هي الحالية ولا أقدم؟

| السؤال | الجواب |
| --- | --- |
| التزام بلاك بوكس اللي القواعد اتقرأت منه | `94945b3f11db1e8c11f17abcd4e0bdd557ffea2a` |
| رأس `master` على الريموت وقت الفحص (2027-01-02T17:17:55+02:00) | `94945b3f11db1e8c11f17abcd4e0bdd557ffea2a` |
| هو نفسه؟ | **أيوه — التزام القواعد هو رأس master الحالي** |
| التزامات بين المثبت ورأس master | 0 |
| ملفات القواعد اللي اتغيرت بينهم | مفيش |

**ملاحظة على `0e92035`:** ده مش رأس master دلوقتي. هو `master` بتاريخ ٢٠٢٧-٠١-٠١ (PR #37)، و**أقدم** من `94945b3` بـ٧ التزامات؛ أي إن `0e92035` سلف لـ`94945b3`، والعكس مش صحيح. فالنسخة المثبتة في الحكم هي الأحدث، مش نسخة قواعد أقدم.

## الأرقام الأربعة

| الرقم | الحالة عند بلاك بوكس | السبب |
| --- | --- | --- |
| `n-birth` | `unverified` | measurement_date_not_recorded |
| `n-death` | `unverified` | measurement_date_not_recorded |
| `n-increase` | `measured_this_run` | كل الحقائق مسجلة |
| `n-pop` | `unverified` | measurement_date_not_recorded |

التوزيع: carried_verified = 0, measured_this_run = 1, stale = 0, unverified = 3.

## الادعاءات

| الادعاء | نصه | المصدر | القياس | الاختبار | جاهزية الدمج | الحالة |
| --- | --- | --- | --- | --- | --- | --- |
| `c-pop` | أكبر مقعد كامل سكانًا عند التكة 6: ميانمار بـ1,397,015,673 نسمة. | fails | holds | holds | not ready | **PARTIAL** |
| `c-birth` | معدل المواليد في ميانمار 29.1 لكل ألف، قراءة 2025. | holds | holds | holds | not ready | **PARTIAL** |
| `c-death` | معدل الوفيات 14.9 لكل ألف، قراءة 2025. | holds | holds | holds | not ready | **PARTIAL** |
| `c-increase` | الزيادة الطبيعية 14.3 لكل ألف (الحساب على القيم غير المقرّبة): 29.1 مواليد ناقص 14.9 وفيات. | holds | holds | holds | not ready | **PARTIAL** |

**صفر PROVEN، أربعة PARTIAL.** قاعدة PROVEN في بلاك بوكس بتطلب بسط ومقام وشجرة والتزام واختبار بيفشل من غيره، وثلاث فجوات مسمّاة لسه مفتوحة. السويت اللي مسجّلة هنا: 290/290 على `b1f32f4` وقت 2027-01-02T17:18:46+02:00.

## الفجوات اللي اتسمكت قبل الدمج

1. **تاريخ السحب مش مسجل.** `retrieved_on` فاضي في `data/fields.csv`، فبلاك بوكس مابيرفعش رقم منقول لـ`carried_verified` ويسقطه لـ`unverified`.
2. **UN DESA ما اتفحصش** (مصدر `pop_total`)، فحكمه `not_decided` والادعاء اللي بيسند عليه غير قابل للنشر.
3. **البيانات dummy**، فكل ادعاء `publishable = false` بحكم العقد.

## اللي إصلاح تاريخ السحب بيعمله واللي مابيعملهوش

Filling retrieved_on and dataset_version for the WDI rows would move those numbers from unverified to carried_verified. It would not make any claim PROVEN: the world is dummy, UN DESA is still not_decided, and merge readiness rests on both.


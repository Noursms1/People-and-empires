import React from 'react';
import { Callout, Closing, Facts, FileCard, Group, Header, NumberedList, Row, Rows } from '@instinct/files';
import { COMMIT } from './commit';
import { acceptance, constantTypes, structuralCheck, undecidedBlocks, employmentNotes, budget, constants, constantsRule, decileRule, dimensions, employmentRule, entityBudgets, excluded, forces, households, institutionLevels, institutionWiring, inventory, investment, named, namedRules, principles, promotion, reports, revolutions, risks, rulings, stages, stageTests, substitutes, testEight, transitions, treaties } from './data';

export function App() {
    return <FileCard>
        <Header
            title="خطة الحياة: التصميم"
            fact={"للمراجعة قبل أي كود · 27 ديسمبر 2026 · متحدث بقراراته · " + (COMMIT.clean ? "sha " + COMMIT.sha.slice(0, 7) : "غير منشورة")}
            intro="نفس المستند، متحدث بقراراته. طبقة حياة تحت الدولة: أجيال، وانتقالات، وأسر موزونة، وأشخاص مسمّون، وخمسة أنظمة، وتلاتة متوصلة بيها: المؤسسات والتقارير والمستشارون. وكل اختبار قبول مربوط بالمرحلة اللي بيقفلها."
        />

        <Group label="sha الصفحة" heading>
            <Facts items={COMMIT.clean ? [
                { label: 'sha البناء', value: COMMIT.sha + ' — الالتزام اللي الصفحة اتبنت منه، محقون وقت البناء من الريبو نفسه ومش مكتوب بإيد.' },
                { label: 'sha المستند', value: COMMIT.doc + ' — آخر التزام غيّر مستند التصميم نفسه.' },
            ] : [
                { label: 'الصفحة غير منشورة', value: 'الشجرة كانت متسخة أو الرقم مش معروف وقت البناء، والرقم اللي على الصفحة مش رقم التزام. الحالة: ' + COMMIT.state },
            ]} />
        </Group>

        <Group label="الأحكام الخمسة والعشرين: كل حكم وجملته في المستند" heading>
            <Rows>
                {rulings.map((ruling, index) => <Row key={ruling.name} number={index + 1} name={ruling.name} detail={ruling.detail} value={ruling.where} valueKnown />)}
            </Rows>
        </Group>

        <Group label="٠. المبدأ والحد" heading>
            <Facts items={principles} />
        </Group>

        <Group label="١. أبعاد الأجيال" heading>
            <Rows>
                {dimensions.map((dimension, index) => <Row key={dimension.name} number={index + 1} name={dimension.name} detail={dimension.detail} value={dimension.value} valueKnown />)}
            </Rows>
            <Callout title="مفتاح الخلية كامل من المرحلة ١" tone="note">
                المرحلة ١ بتبني المفتاح بكل أبعاده، فالأعداد البنيوية للأبعاد بتتقرأ من المرحلة ١. أما حدود التصنيف اللي بتوزع الناس على الحالات (سن العمل الأدنى، وحد الساعات، وسن التقاعد) فبتتقرأ من المرحلة ٢ لأنها بتصنّف أشخاص مش بتبني مفتاح.
            </Callout>
            <Callout title="18 شريحة عمرية، والإقليم في الجداء" tone="note">
                الشرائح: 0-4، 5-9، …، 80-84، 85+، والشريحة الأخيرة مفتوحة، ومفيش 100+ منفصلة تتداخل معاها. المساحة بدون الإقليم: 417,600 خلية. بـ8 أقاليم: 3,340,800. بـ20 إقليم: 8,352,000. الرقم القديم 19 شريحة و182,400 كان غلط مرتين: شريحة مالهاش وجود، وإقليم ناقص من الجداء.
            </Callout>
            <Callout title="التخزين متخلخل، وحجمه لسه مقاس" tone="note">
                الخلايا المشغولة بس، وقناع استحالة بيشيل التركيبات المستحيلة. حجم الخلايا المشغولة تقدير غير مقاس لحد المرحلة ١ اللي هتقيسه. والدمج مسموح في العمر والدخل بس، والخلية المدمجة بتحمل عدد اللي اندمج فيها.
            </Callout>
        </Group>

        <Group label="١-أ. حالة العمل: حالة أساسية واحدة" heading>
            <Rows>
                {employmentRule.map((state, index) => <Row key={state.name} number={index + 1} name={state.name} detail={state.detail} value={state.value} valueKnown />)}
            </Rows>
            <NumberedList items={employmentNotes} />
        </Group>

        <Group label="١-ب. العشرات: عشر الأسرة" heading>
            <Facts items={decileRule} />
        </Group>

        <Group label="٢. الانتقالات" heading>
            <Rows>
                {transitions.map((transition, index) => <Row key={transition.name} number={index + 1} name={transition.name} detail={transition.detail} value={transition.value} valueKnown />)}
            </Rows>
            <Callout title="قاعدة الشاغر، والاستثناء اللي كان بيناقضها" tone="warning">
                القاعدة: الشاغر بيتغطى من باحث عن شغل أو داخل جديد، مش من مشتغل في نفس المهنة. والاستثناء بشروطه التلاتة كلها: المهنة تتطلب مؤهل مفيش باحث بيحمله، وصاحب العمل بيدفع علاوة استقطاب مسجلة، والسلسلة بتتقفل في حد أقصى من الوصلات. واللي مابيتقفلش بيتسجل «شاغر من غير مؤهل».
            </Callout>
        </Group>

        <Group label="٣. أوزان عينة الأسر" heading>
            <Facts items={households} />
        </Group>

        <Group label="٤. حدود الطبقة المسمّاة" heading>
            <Rows>
                {named.map((layer, index) => <Row key={layer.name} number={index + 1} name={layer.name} detail={layer.detail} value={layer.value} valueKnown />)}
            </Rows>
            <Callout title="الإجمالي 1,205 للكاملة و157 للخفيفة" tone="warning">
                السقف بيعد شاغلي المناصب الأساسية بس. اللي فقد منصبه (مقال أو منفي أو متقاعد) بيفضل في السجل كحالة بره السقف وبلا منصب أساسي، ومابيتطلبش منه منصب اسمي. وكل شخص مسمّى ليه صف في السكان، والسجل بيشاور عليه.
            </Callout>
            <Facts items={namedRules} />
        </Group>

        <Group label="٥. المؤسسات كطبقة" heading>
            <Facts items={institutionLevels} />
            <Rows>
                {institutionWiring.map((wire, index) => <Row key={wire.name} number={index + 1} name={wire.name} detail={wire.detail} value={wire.value} valueKnown />)}
            </Rows>
            <Callout title="الإنشاء والإغلاق قرارات مش قفزات" tone="warning">
                نسبة الطلب على الطاقة تعدي 1.10 بتفتح مقترح مشروع مش مؤسسة: القرار عند الكيان المالك، والتمويل بند في ميزانيته، والبناء بمدة وعمالة ومواد، والطاقة بتظهر لما المشروع يخلص. فمصدر الطاقة واحد: مشروع مكتمل، أو حالة أولية معلنة قبل المرحلة ٥. والاستغلال تحت 0.50 لـ12 تكة بيفتح قرار إغلاق بشطب الأصل، ومفيش مؤسسة بتختفي في تكة.
            </Callout>
        </Group>

        <Group label="٥-أ. الشرطة والجيش" heading>
            <Facts items={forces} />
        </Group>

        <Group label="٥-ب. ميزانيات الكيانات" heading>
            <NumberedList items={entityBudgets} />
        </Group>

        <Group label="٦. التقارير" heading>
            <Rows>
                {reports.map((report, index) => <Row key={report.name} number={index + 1} name={report.name} detail={report.detail} value={report.value} valueKnown />)}
            </Rows>
            <Callout title="المقام التشغيلي وتغطية البيانات مش حاجة واحدة" tone="warning">
                المقام التشغيلي مؤشر أداء: نسبة الأسرّة المشغولة، ونسبة اللي أدوا الاختبار. وتغطية البيانات تلات أجزاء لازم تجمع 100: معروف + مفترض + ناقص، وكل تقرير بيطبع التلاتة بأرقامهم مش نسبة واحدة، لأن النسبة الواحدة بتخبي الفرق بين «مش عارف» و«فترضت».
            </Callout>
            <Callout title="قراءة من نفس الدفتر" tone="note">
                ربح الشركة = الإيراد − (أجور + مشتريات + ضرايب)، والأجور في دخل الأسر، والضرايب في إيراد الدولة، ودخل الأسرة − الإنفاق = المدخرات، والإنفاق النهائي للكيانات بيتجمع على بنود COFOG بعد استبعاد التحويلات.
            </Callout>
        </Group>

        <Group label="٧. الاستثمار والإنتاج" heading>
            <Rows>
                {investment.map((item, index) => <Row key={item.name} number={index + 1} name={item.name} detail={item.detail} value={item.value} valueKnown />)}
            </Rows>
        </Group>

        <Group label="٨. المعاهدات والتسويات والحرب" heading>
            <Rows>
                {treaties.map((item, index) => <Row key={item.name} number={index + 1} name={item.name} detail={item.detail} value={item.value} valueKnown />)}
            </Rows>
        </Group>

        <Group label="٩. الثورات" heading>
            <Rows>
                {revolutions.map((item, index) => <Row key={item.name} number={index + 1} name={item.name} detail={item.detail} value={item.value} valueKnown />)}
            </Rows>
        </Group>

        <Group label="١٠. ترقية الدولة الخفيفة لكاملة" heading>
            <NumberedList items={promotion} />
        </Group>

        <Group label="١١. الاختبارات" heading>
            <Rows>
                {acceptance.map((test, index) => <Row key={test.name} number={index + 1} name={test.name} detail={test.detail} value={test.value} valueKnown />)}
            </Rows>
            <Callout title="العدد: سبعة قايمة، وواحد مقرر ولسه مش في tests/، وأربعة جداد (٩–١٢) — اتناشر في الإجمالي" tone="warning">
                سطر الاختبار ٨ في الجدول فوق، وسنده في النص اللي بعده، والاختبارات ٩–١٢ في جدولهم تحت. وفوق الاختبارات فيه فحص مش اختبار: «فحص ملكية الحالة»، المرحلة صفر، بيتشغّل مع كل مرحلة، ومابيتعدش في الاتناشر ولا بيقفل مرحلة.
            </Callout>
            <Rows>
                {structuralCheck.map((row, index) => <Row key={row.name} number={index + 1} name={row.name} detail={row.detail} value={row.value} valueKnown />)}
            </Rows>
            <Callout title="الاختبار ٨ مقرر، بستة بنود، بيقفل المرحلة ٢" tone="note">
                حالته النهاردة: بيفشل، لأن حالة العالم فيها صفر أشخاص مسمّين وصفر مناصب وصفر جواسيس. الاختبار متكتب في proposals/test_named_layer.py بره tests/، وبيتنقل لـtests/ أول ما المرحلة ٢ تبدأ.
            </Callout>
            <Rows>
                {testEight.map((clause, index) => <Row key={clause.name} number={index + 1} name={clause.name} detail={clause.detail} value={clause.value} valueKnown />)}
            </Rows>
            <Callout title="و١ و٣ و٥ و٧ بيثبتوا المحاسبة مش صحة النموذج" tone="warning">
                الاختبار ١ بيثبت إن وفيات الحرب دخلت السكان، مش إن نموذج الخسائر صح. الاختبار ٣ بيثبت إن كلفة معاهدة أو بناء وصلت الدفتر، مش إن المشروع خلص وطلع طاقة. الاختبار ٥ عن المدرسة والمستشفى مش المصنع والإسكان والبنية التحتية. والاختبار ٧ عن أوزان التصويت مش صحة معاهدة ولا اكتشاف إخلال ولا تنفيذ جزاء. فمفيش حاجة تبان مغطاة باختبار محاسبة عام وهي مش مغطاة.
            </Callout>
            <Rows>
                {stageTests.map((test, index) => <Row key={test.name} number={index + 1} name={test.name} detail={test.detail} value={test.value} valueKnown />)}
            </Rows>
            <Callout title="المراحل" tone="note">
                {stages.map((stage) => stage.name + ' ' + stage.detail).join(' · ')}
            </Callout>
            <Callout title="الاعتماد بين المراحل، والبدائل المؤقتة بالاسم" tone="warning">
                التقسيم تنفيذ، ومسموح بس بشرط إن كل مرحلة مبكرة تعلن بديلها المؤقت: الولاء والجهوزية قبل ٥ من المدخلات المقاسة، والطاقة قبل ٥ حالة أولية معلنة، وتصريح الجاسوس قبل ٥ من جودة المؤسسة، وسلسلة القيادة قبل ٦ من علاقة الوحدة بأبويها. والحرب مابتستناش حاجة بعد ٦ لأن الخلايا والدفتر موجودين من ١ و٢.
            </Callout>
            <Rows>
                {substitutes.map((sub, index) => <Row key={sub.name} number={index + 1} name={sub.name} detail={sub.detail} value={sub.value} valueKnown />)}
            </Rows>
            <Callout title="الهجرة بتتطابق عالميًا" tone="note">
                اللي بيخرج من دولة بيدخل دولة تانية، فمجموع صافي الهجرة في العالم = صفر. مفيش دولة بتحسب صافي هجرتها لوحدها.
            </Callout>
        </Group>

        <Group label="١٢. الميزانية والحتمية" heading>
            <Facts items={budget} />
        </Group>

        <Group label="١٣. اللي مش في التصميم" heading>
            <NumberedList items={excluded} />
        </Group>

        <Group label="١٤. المخاطر" heading>
            <Rows>
                {risks.map((risk, index) => <Row key={risk.name} number={index + 1} name={risk.name} detail={risk.detail} value={risk.value} valueKnown />)}
            </Rows>
        </Group>

        <Group label="١٥. وين تعيش أرقام التصميم دي" heading>
            <Facts items={constantsRule} />
            <Rows>
                {constantTypes.map((type, index) => <Row key={type.name} number={index + 1} name={type.name} detail={type.detail} value={type.value} valueKnown />)}
            </Rows>
            <Callout title="ترتيب الحجب في الزمن مختلف عن حجمه" tone="note">
                المرحلة ٥ أكبر حزمة غير مقررة (13)، لكن أول حجب في الزمن هو المرحلة ٢ بخمسة لأن الكود بيوصلها الأول. وأرقام المرحلة ٥ هي الأصعب في التصميم، وأرقام المرحلة ٢ هي الأقرب للاحتياج.
            </Callout>
            <Callout title="ميزانية الأداء بره هوية العالم" tone="warning">
                معاملات المحاكاة وحدود العينات وبنية المخطط والسياسة والقواعد بتدخل ملف القيم، لكن ميزانية الأداء بتتغير من غير ما تتغير بصمة عالم شغال.
            </Callout>
            <Callout title="٢٧ من الـ٤٥ غير مقرر، و١٨ مقرر، وتوزيع الحجب بيقول فين الشغل" tone="note">
                المرحلة ٥ شايلة أكبر حجب بـ13 ثابت، فدي اللي محتاجة أرقامها أول. والمراحل ١ و٣ و٤ مافيهاش ثابت غير مقرر بتحجبها دلوقتي.
            </Callout>
            <Rows>
                {undecidedBlocks.map((row, index) => <Row key={row.name} number={index + 1} name={row.name} detail={row.detail} value={row.value} valueKnown />)}
            </Rows>
            <Callout title="جرد الثوابت: 45 ثابت بنوعه ومالكه ومرحلته" tone="note">
                كل ثابت باسمه ووحدته ومعناه وقيمته أو حالته ونوعه ومالكه وأول مرحلة بتقراه واللي بيمنعه. والملف الموقّع بيحمل الـ18 المقررة بس، والجرد سجل حالة بره الحمولة مربوط بالالتزام اللي فيه المستند.
            </Callout>
            <Rows>
                {inventory.map((constant, index) => <Row key={constant.name} number={index + 1} name={constant.name} detail={constant.detail} value={constant.value} valueKnown />)}
            </Rows>
        </Group>

        <Closing>{COMMIT.clean
                ? "التصميم للمراجعة. مفيش كود قبل ما النسخة دي توقع، ومفيش مرحلة بتقرا ثابت غير مقرر. · sha " + COMMIT.sha + " — الالتزام اللي الصفحة دي اتبنت منه، محقون وقت البناء من الريبو نفسه ومش مكتوب بإيد."
                : "الصفحة دي غير منشورة: الشجرة كانت متسخة أو الرقم مش معروف وقت البناء، والرقم اللي على الصفحة مش رقم التزام. · الحالة: " + COMMIT.state}</Closing>
    </FileCard>;
}

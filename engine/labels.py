"""Every text the interface shows, in the six languages of the first batch.

One key per text, and every key carries all six languages. The keys live here and
nowhere else: the server reads them, the view asks for them by key, and no script under
`play/` holds a sentence of its own. A text that is added anywhere else is a bug, and
`tests/test_i18n.py` fails on one.

The six are the United Nations' official languages. Arabic is what the interface speaks
today and it stays the default; English is the safety net a missing key falls to. That
fall is a runtime guard, not a substitute for a complete dictionary: the test asserts
every key is present in every language, and its denominator is keys x languages.

Placeholders are written `{name}` and filled two ways: `str.format` on the server and a
`{name}` replacement in the view. A language that drops a placeholder is a broken
sentence, so the test compares each language's placeholders with the default's.

What is deliberately not here: country names. A country's name comes from the browser's
`Intl.DisplayNames`, by code, in the reader's language (play/country-codes.json holds the
alpha-3 to alpha-2 code table that API needs, and no names). A subsurface entity has no
name at all: its label is its code and `underground.entity`.
"""
import sys

# The first batch: the six official languages of the United Nations.
LANGUAGES = ("ar", "en", "fr", "es", "ru", "zh")

# The language the interface speaks today, and the one a missing key falls back to.
DEFAULT_LANGUAGE = "ar"
FALLBACK_LANGUAGE = "en"

# The languages written right to left. The rest are left to right.
RTL_LANGUAGES = ("ar",)

# One row per key: the key's text in each language. No row may leave a language out,
# and no value may be empty; `tests/test_i18n.py` counts both against keys x languages.
TEXT = {
    # the document and the bar above the map
    "ui.title": {
        "ar": "شعوب وإمبراطوريات",
        "en": "Peoples and Empires",
        "fr": "Peuples et Empires",
        "es": "Pueblos e Imperios",
        "ru": "Народы и империи",
        "zh": "民族与帝国",
    },
    "language.label": {
        "ar": "اللغة",
        "en": "Language",
        "fr": "Langue",
        "es": "Idioma",
        "ru": "Язык",
        "zh": "语言",
    },
    # Each language's own name, in its own script: a picker a reader can read whatever
    # language the interface is in at the moment.
    "language.ar": {
        "ar": "العربية",
        "en": "العربية",
        "fr": "العربية",
        "es": "العربية",
        "ru": "العربية",
        "zh": "العربية",
    },
    "language.en": {
        "ar": "English",
        "en": "English",
        "fr": "English",
        "es": "English",
        "ru": "English",
        "zh": "English",
    },
    "language.fr": {
        "ar": "Français",
        "en": "Français",
        "fr": "Français",
        "es": "Français",
        "ru": "Français",
        "zh": "Français",
    },
    "language.es": {
        "ar": "Español",
        "en": "Español",
        "fr": "Español",
        "es": "Español",
        "ru": "Español",
        "zh": "Español",
    },
    "language.ru": {
        "ar": "Русский",
        "en": "Русский",
        "fr": "Русский",
        "es": "Русский",
        "ru": "Русский",
        "zh": "Русский",
    },
    "language.zh": {
        "ar": "中文",
        "en": "中文",
        "fr": "中文",
        "es": "中文",
        "ru": "中文",
        "zh": "中文",
    },
    # the control panel's top bar
    "panel.tick_line": {
        "ar": "تكة {tick} · {player}",
        "en": "Tick {tick} · {player}",
        "fr": "Tour {tick} · {player}",
        "es": "Turno {tick} · {player}",
        "ru": "Ход {tick} · {player}",
        "zh": "回合 {tick} · {player}",
    },
    "panel.step_one": {
        "ar": "تكة واحدة",
        "en": "One tick",
        "fr": "Un tour",
        "es": "Un turno",
        "ru": "Один ход",
        "zh": "前进一回合",
    },
    "panel.step_twelve": {
        "ar": "+12 تكة",
        "en": "+12 ticks",
        "fr": "+12 tours",
        "es": "+12 turnos",
        "ru": "+12 ходов",
        "zh": "+12 回合",
    },
    "panel.new_game": {
        "ar": "لعبة جديدة",
        "en": "New game",
        "fr": "Nouvelle partie",
        "es": "Partida nueva",
        "ru": "Новая игра",
        "zh": "新游戏",
    },
    "panel.dummy_banner": {
        "ar": "عالم تجريبي (DUMMY) — الأرقام تركيبية، مش قياسات حقيقية",
        "en": "Dummy world (DUMMY) — the numbers are synthetic, not real measurements",
        "fr": "Monde fictif (DUMMY) — les chiffres sont fabriqués, pas des mesures réelles",
        "es": "Mundo ficticio (DUMMY) — las cifras son sintéticas, no mediciones reales",
        "ru": "Фиктивный мир (DUMMY) — числа синтетические, а не настоящие измерения",
        "zh": "虚拟世界（DUMMY）——数字为合成数据，并非真实测量",
    },
    # the sheet's tabs and its fold
    "tab.player": {
        "ar": "اللاعب",
        "en": "Player",
        "fr": "Joueur",
        "es": "Jugador",
        "ru": "Игрок",
        "zh": "玩家",
    },
    "tab.world": {
        "ar": "العالم",
        "en": "World",
        "fr": "Monde",
        "es": "Mundo",
        "ru": "Мир",
        "zh": "世界",
    },
    "tab.country": {
        "ar": "دولة",
        "en": "Country",
        "fr": "Pays",
        "es": "País",
        "ru": "Страна",
        "zh": "国家",
    },
    "panel.collapse": {
        "ar": "إخفاء ▾",
        "en": "Hide ▾",
        "fr": "Masquer ▾",
        "es": "Ocultar ▾",
        "ru": "Скрыть ▾",
        "zh": "收起 ▾",
    },
    "panel.expand": {
        "ar": "إظهار ▴",
        "en": "Show ▴",
        "fr": "Afficher ▴",
        "es": "Mostrar ▴",
        "ru": "Показать ▴",
        "zh": "展开 ▴",
    },
    # shared words: an unmeasured value, an assumed one
    "common.not_measured": {
        "ar": "مش مقاسة",
        "en": "not measured",
        "fr": "non mesuré",
        "es": "no medida",
        "ru": "не измерено",
        "zh": "未测量",
    },
    "common.assumed": {
        "ar": "مفترض",
        "en": "assumed",
        "fr": "supposé",
        "es": "supuesto",
        "ru": "предположительно",
        "zh": "推定",
    },
    # the seven life layers, by key. `engine/derive.COMPONENTS` fixes the keys.
    "layer.food": {
        "ar": "الأكل",
        "en": "Food",
        "fr": "Alimentation",
        "es": "Alimentación",
        "ru": "Питание",
        "zh": "食物",
    },
    "layer.jobs": {
        "ar": "الشغل",
        "en": "Jobs",
        "fr": "Emploi",
        "es": "Empleo",
        "ru": "Работа",
        "zh": "就业",
    },
    "layer.security": {
        "ar": "الأمن",
        "en": "Security",
        "fr": "Sécurité",
        "es": "Seguridad",
        "ru": "Безопасность",
        "zh": "安全",
    },
    "layer.services": {
        "ar": "الخدمات",
        "en": "Services",
        "fr": "Services",
        "es": "Servicios",
        "ru": "Услуги",
        "zh": "服务",
    },
    "layer.corruption": {
        "ar": "الفساد",
        "en": "Corruption",
        "fr": "Corruption",
        "es": "Corrupción",
        "ru": "Коррупция",
        "zh": "腐败",
    },
    "layer.tax": {
        "ar": "الضرائب",
        "en": "Taxes",
        "fr": "Impôts",
        "es": "Impuestos",
        "ru": "Налоги",
        "zh": "税收",
    },
    "layer.freedoms": {
        "ar": "الحريات",
        "en": "Freedoms",
        "fr": "Libertés",
        "es": "Libertades",
        "ru": "Свободы",
        "zh": "自由",
    },
    "panel.layers_heading": {
        "ar": "طبقات الحياة السبع (أوزان {version})",
        "en": "The seven life layers (weights {version})",
        "fr": "Les sept couches de vie (poids {version})",
        "es": "Las siete capas de vida (pesos {version})",
        "ru": "Семь слоёв жизни (веса {version})",
        "zh": "七个生活层（权重 {version}）",
    },
    # the country card's numbers
    "stat.sat": {
        "ar": "الرضا",
        "en": "Satisfaction",
        "fr": "Satisfaction",
        "es": "Satisfacción",
        "ru": "Удовлетворённость",
        "zh": "满意度",
    },
    "stat.pop": {
        "ar": "السكان",
        "en": "Population",
        "fr": "Population",
        "es": "Población",
        "ru": "Население",
        "zh": "人口",
    },
    "stat.gdp": {
        "ar": "الناتج",
        "en": "Output",
        "fr": "Production",
        "es": "Producción",
        "ru": "Выпуск",
        "zh": "产出",
    },
    "stat.gdppc": {
        "ar": "نصيب الفرد",
        "en": "Per person",
        "fr": "Par habitant",
        "es": "Por persona",
        "ru": "На человека",
        "zh": "人均",
    },
    "stat.debt": {
        "ar": "الدين / الناتج",
        "en": "Debt / output",
        "fr": "Dette / production",
        "es": "Deuda / producción",
        "ru": "Долг / выпуск",
        "zh": "债务 / 产出",
    },
    "stat.infl": {
        "ar": "التضخم",
        "en": "Inflation",
        "fr": "Inflation",
        "es": "Inflación",
        "ru": "Инфляция",
        "zh": "通胀",
    },
    "stat.legit": {
        "ar": "الشرعية",
        "en": "Legitimacy",
        "fr": "Légitimité",
        "es": "Legitimidad",
        "ru": "Легитимность",
        "zh": "合法性",
    },
    "stat.stab": {
        "ar": "الاستقرار",
        "en": "Stability",
        "fr": "Stabilité",
        "es": "Estabilidad",
        "ru": "Стабильность",
        "zh": "稳定",
    },
    "stat.opp": {
        "ar": "المعارضة",
        "en": "Opposition",
        "fr": "Opposition",
        "es": "Oposición",
        "ru": "Оппозиция",
        "zh": "反对派",
    },
    "stat.unknown": {
        "ar": "حقول ناقصة",
        "en": "Missing fields",
        "fr": "Champs manquants",
        "es": "Campos faltantes",
        "ru": "Недостающие поля",
        "zh": "缺失字段",
    },
    "panel.tier_full": {
        "ar": "محاكاة كاملة",
        "en": "Full simulation",
        "fr": "Simulation complète",
        "es": "Simulación completa",
        "ru": "Полная симуляция",
        "zh": "完整模拟",
    },
    "panel.tier_light": {
        "ar": "محاكاة أخف",
        "en": "Lighter simulation",
        "fr": "Simulation allégée",
        "es": "Simulación ligera",
        "ru": "Облегчённая симуляция",
        "zh": "简化模拟",
    },
    # satisfaction coverage: known, assumed, missing, and the denominator beside them
    "coverage.not_measured": {
        "ar": "تغطية الرضا: مش مقاسة",
        "en": "Satisfaction coverage: not measured",
        "fr": "Couverture de la satisfaction : non mesurée",
        "es": "Cobertura de satisfacción: no medida",
        "ru": "Покрытие удовлетворённости: не измерено",
        "zh": "满意度覆盖：未测量",
    },
    "coverage.known_and_missing": {
        "ar": "تغطية الرضا: {known}% معروفة، والباقي ({missing}%) ناقص",
        "en": "Satisfaction coverage: {known}% known, the rest ({missing}%) missing",
        "fr": "Couverture de la satisfaction : {known} % connue, le reste ({missing} %) manquant",
        "es": "Cobertura de satisfacción: {known} % conocida, el resto ({missing} %) faltante",
        "ru": "Покрытие удовлетворённости: {known}% известно, остальные ({missing}%) отсутствуют",
        "zh": "满意度覆盖：{known}% 已知，其余（{missing}%）缺失",
    },
    "coverage.split_rule": {
        "ar": "معروف + مفترض + ناقص = 100",
        "en": "Known + assumed + missing = 100",
        "fr": "Connu + supposé + manquant = 100",
        "es": "Conocido + supuesto + faltante = 100",
        "ru": "Известно + предположительно + отсутствует = 100",
        "zh": "已知 + 推定 + 缺失 = 100",
    },
    "coverage.legend_known": {
        "ar": "معروف {value}%",
        "en": "Known {value}%",
        "fr": "Connu {value} %",
        "es": "Conocido {value} %",
        "ru": "Известно {value}%",
        "zh": "已知 {value}%",
    },
    "coverage.legend_assumed": {
        "ar": "مفترض {value}%",
        "en": "Assumed {value}%",
        "fr": "Supposé {value} %",
        "es": "Supuesto {value} %",
        "ru": "Предположительно {value}%",
        "zh": "推定 {value}%",
    },
    "coverage.legend_missing": {
        "ar": "ناقص {value}%",
        "en": "Missing {value}%",
        "fr": "Manquant {value} %",
        "es": "Faltante {value} %",
        "ru": "Отсутствует {value}%",
        "zh": "缺失 {value}%",
    },
    # the player's policy sliders
    "policy.heading": {
        "ar": "سياسات اللاعب (تُطبّق فوراً وتُحفظ)",
        "en": "Player policies (applied at once and saved)",
        "fr": "Politiques du joueur (appliquées aussitôt et enregistrées)",
        "es": "Políticas del jugador (se aplican al instante y se guardan)",
        "ru": "Политика игрока (применяется сразу и сохраняется)",
        "zh": "玩家政策（立即生效并保存）",
    },
    "policy.tax": {
        "ar": "الضريبة",
        "en": "Tax",
        "fr": "Impôt",
        "es": "Impuesto",
        "ru": "Налог",
        "zh": "税率",
    },
    "policy.mil": {
        "ar": "الإنفاق العسكري",
        "en": "Military spending",
        "fr": "Dépenses militaires",
        "es": "Gasto militar",
        "ru": "Военные расходы",
        "zh": "军费",
    },
    # the world tab
    "world.summary": {
        "ar": "ملخص العالم",
        "en": "World summary",
        "fr": "Résumé du monde",
        "es": "Resumen del mundo",
        "ru": "Сводка мира",
        "zh": "世界概览",
    },
    "world.sat_mean": {
        "ar": "متوسط الرضا",
        "en": "Mean satisfaction",
        "fr": "Satisfaction moyenne",
        "es": "Satisfacción media",
        "ru": "Средняя удовлетворённость",
        "zh": "平均满意度",
    },
    "world.crisis": {
        "ar": "دول في أزمة",
        "en": "Countries in crisis",
        "fr": "Pays en crise",
        "es": "Países en crisis",
        "ru": "Страны в кризисе",
        "zh": "危机中的国家",
    },
    "world.unknown_sat": {
        "ar": "رضا ناقص",
        "en": "Missing satisfaction",
        "fr": "Satisfaction manquante",
        "es": "Satisfacción faltante",
        "ru": "Отсутствует удовлетворённость",
        "zh": "缺失满意度",
    },
    "world.full_known": {
        "ar": "معروف بالكامل",
        "en": "Fully known",
        "fr": "Entièrement connu",
        "es": "Totalmente conocido",
        "ru": "Полностью известно",
        "zh": "完全已知",
    },
    "world.top": {
        "ar": "أعلى الرضا (اضغط لعرض الدولة)",
        "en": "Highest satisfaction (tap to open the country)",
        "fr": "Satisfaction la plus haute (touchez pour ouvrir le pays)",
        "es": "Mayor satisfacción (toque para abrir el país)",
        "ru": "Наибольшая удовлетворённость (нажмите, чтобы открыть страну)",
        "zh": "满意度最高（点击查看国家）",
    },
    # the country tab
    "country.search": {
        "ar": "ابحث بالاسم أو الكود…",
        "en": "Search by name or code…",
        "fr": "Chercher par nom ou code…",
        "es": "Buscar por nombre o código…",
        "ru": "Поиск по названию или коду…",
        "zh": "按名称或代码搜索…",
    },
    "country.hint": {
        "ar": "اضغط على دولة من الخريطة أو القائمة لعرض تفاصيلها.",
        "en": "Tap a country on the map or in the list to see its details.",
        "fr": "Touchez un pays sur la carte ou dans la liste pour voir ses détails.",
        "es": "Toque un país en el mapa o en la lista para ver sus detalles.",
        "ru": "Нажмите на страну на карте или в списке, чтобы увидеть подробности.",
        "zh": "点击地图或列表中的国家查看详情。",
    },
    "country.none": {
        "ar": "لا توجد دولة.",
        "en": "No country.",
        "fr": "Aucun pays.",
        "es": "Ningún país.",
        "ru": "Нет страны.",
        "zh": "没有国家。",
    },
    # the technical line under the sheet
    "env.line": {
        "ar": "البيئة: Python {python} · {machine} · {libc} · قيم {values_version}",
        "en": "Environment: Python {python} · {machine} · {libc} · values {values_version}",
        "fr": "Environnement : Python {python} · {machine} · {libc} · valeurs {values_version}",
        "es": "Entorno: Python {python} · {machine} · {libc} · valores {values_version}",
        "ru": "Среда: Python {python} · {machine} · {libc} · значения {values_version}",
        "zh": "环境：Python {python} · {machine} · {libc} · 数值 {values_version}",
    },
    # the map: its bars, its legend, its tooltips
    "map.layers_aria": {
        "ar": "طبقات الحياة السبع",
        "en": "The seven life layers",
        "fr": "Les sept couches de vie",
        "es": "Las siete capas de vida",
        "ru": "Семь слоёв жизни",
        "zh": "七个生活层",
    },
    "map.zoom_in": {
        "ar": "تكبير",
        "en": "Zoom in",
        "fr": "Zoom avant",
        "es": "Acercar",
        "ru": "Приблизить",
        "zh": "放大",
    },
    "map.zoom_out": {
        "ar": "تصغير",
        "en": "Zoom out",
        "fr": "Zoom arrière",
        "es": "Alejar",
        "ru": "Отдалить",
        "zh": "缩小",
    },
    "map.zoom_focus": {
        "ar": "تركيز على اللاعب",
        "en": "Focus the player",
        "fr": "Centrer sur le joueur",
        "es": "Centrar en el jugador",
        "ru": "Показать игрока",
        "zh": "定位到玩家",
    },
    "map.zoom_world": {
        "ar": "العالم كله",
        "en": "The whole world",
        "fr": "Le monde entier",
        "es": "El mundo entero",
        "ru": "Весь мир",
        "zh": "整个世界",
    },
    "map.sat_label": {
        "ar": "الرضا المركّب",
        "en": "Composite satisfaction",
        "fr": "Satisfaction composite",
        "es": "Satisfacción compuesta",
        "ru": "Составная удовлетворённость",
        "zh": "综合满意度",
    },
    "map.layer_title": {
        "ar": "{label} — وزن {weight}%",
        "en": "{label} — weight {weight}%",
        "fr": "{label} — poids {weight} %",
        "es": "{label} — peso {weight} %",
        "ru": "{label} — вес {weight}%",
        "zh": "{label} — 权重 {weight}%",
    },
    "map.under_badge": {
        "ar": "عرض",
        "en": "view",
        "fr": "vue",
        "es": "vista",
        "ru": "просмотр",
        "zh": "视图",
    },
    "map.legend_title_plain": {
        "ar": "{label}",
        "en": "{label}",
        "fr": "{label}",
        "es": "{label}",
        "ru": "{label}",
        "zh": "{label}",
    },
    "map.legend_title_layer": {
        "ar": "طبقة {label} ({weight}% من الرضا)",
        "en": "{label} layer ({weight}% of satisfaction)",
        "fr": "Couche {label} ({weight} % de la satisfaction)",
        "es": "Capa {label} ({weight} % de la satisfacción)",
        "ru": "Слой «{label}» ({weight}% удовлетворённости)",
        "zh": "{label}层（占满意度 {weight}%）",
    },
    "map.legend_mean": {
        "ar": "متوسط الخريطة: {value}",
        "en": "Map mean: {value}",
        "fr": "Moyenne de la carte : {value}",
        "es": "Media del mapa: {value}",
        "ru": "Среднее по карте: {value}",
        "zh": "地图平均值：{value}",
    },
    "map.dummy_banner": {
        "ar": "عالم تجريبي (DUMMY): الأرقام تركيبية",
        "en": "Dummy world (DUMMY): the numbers are synthetic",
        "fr": "Monde fictif (DUMMY) : les chiffres sont fabriqués",
        "es": "Mundo ficticio (DUMMY): las cifras son sintéticas",
        "ru": "Фиктивный мир (DUMMY): числа синтетические",
        "zh": "虚拟世界（DUMMY）：数字为合成数据",
    },
    "map.back_to_sat": {
        "ar": "العودة للرضا المركّب",
        "en": "Back to composite satisfaction",
        "fr": "Revenir à la satisfaction composite",
        "es": "Volver a la satisfacción compuesta",
        "ru": "Вернуться к составной удовлетворённости",
        "zh": "返回综合满意度",
    },
    "map.tip_coverage": {
        "ar": "تغطية {value}%",
        "en": "coverage {value}%",
        "fr": "couverture {value} %",
        "es": "cobertura {value} %",
        "ru": "покрытие {value}%",
        "zh": "覆盖 {value}%",
    },
    # the underground layer: its name, what a buried entity is called, and the dictionary
    "underground.layer": {
        "ar": "تحت السطح",
        "en": "Below the surface",
        "fr": "Sous la surface",
        "es": "Bajo la superficie",
        "ru": "Под поверхностью",
        "zh": "地表之下",
    },
    "underground.entity": {
        "ar": "كيان تحت السطح",
        "en": "a subsurface entity",
        "fr": "une entité sous la surface",
        "es": "una entidad bajo la superficie",
        "ru": "подповерхностная сущность",
        "zh": "地表之下的实体",
    },
    "underground.not_deciphered": {
        "ar": "مش مفكوكة",
        "en": "not deciphered",
        "fr": "non déchiffré",
        "es": "sin descifrar",
        "ru": "не расшифровано",
        "zh": "未破译",
    },
    "underground.depth_unit": {
        "ar": "مستوى عرض تحت السطح، مش قياس",
        "en": "a display level below the surface, not a measurement",
        "fr": "un niveau d'affichage sous la surface, pas une mesure",
        "es": "un nivel de visualización bajo la superficie, no una medida",
        "ru": "уровень отображения под поверхностью, не измерение",
        "zh": "地表之下的显示层级，并非测量",
    },
    "underground.legend": {
        "ar": "طبقة {layer}: {entities} — مكعبات تحت الأرض، العمق {depth_unit}.",
        "en": "Layer {layer}: {entities} — cubes underground, depth {depth_unit}.",
        "fr": "Couche {layer} : {entities} — des cubes sous terre, profondeur {depth_unit}.",
        "es": "Capa {layer}: {entities} — cubos bajo tierra, profundidad {depth_unit}.",
        "ru": "Слой «{layer}»: {entities} — кубы под землёй, глубина {depth_unit}.",
        "zh": "{layer}层：{entities}——地下方块，深度 {depth_unit}。",
    },
    "underground.dictionary": {
        "ar": "قاموس {layer}: {known} من 100 معروف ({deciphered} من {terms}) · {not_deciphered}",
        "en": "{layer} dictionary: {known} of 100 known ({deciphered} of {terms}) · {not_deciphered}",
        "fr": "Dictionnaire {layer} : {known} sur 100 connu ({deciphered} sur {terms}) · {not_deciphered}",
        "es": "Diccionario {layer}: {known} de 100 conocido ({deciphered} de {terms}) · {not_deciphered}",
        "ru": "Словарь «{layer}»: {known} из 100 известно ({deciphered} из {terms}) · {not_deciphered}",
        "zh": "{layer}词典：100 个中已知 {known}（{terms} 个中 {deciphered} 个）· {not_deciphered}",
    },
    "legend.toggle_open": {
        "ar": "إظهار",
        "en": "Show",
        "fr": "Afficher",
        "es": "Mostrar",
        "ru": "Показать",
        "zh": "展开",
    },
    "legend.toggle_close": {
        "ar": "إخفاء",
        "en": "Hide",
        "fr": "Masquer",
        "es": "Ocultar",
        "ru": "Скрыть",
        "zh": "收起",
    },
    "underground.position": {
        "ar": "موضع المكدس مركز بصمة العرض: موضع عرضي، مش قياس جغرافي",
        "en": "The stack sits at the centre of the display footprint: a display position, not a geographic measurement",
        "fr": "La pile est au centre de l'empreinte affichée : une position d'affichage, pas une mesure géographique",
        "es": "La pila está en el centro de la huella mostrada: una posición de visualización, no una medida geográfica",
        "ru": "Стопка стоит в центре отображаемого контура: позиция отображения, а не географическое измерение",
        "zh": "堆叠位于显示轮廓的中心：这是显示位置，并非地理测量",
    },
    "underground.term": {
        "ar": "مكوّن تحت السطح",
        "en": "a subsurface component",
        "fr": "un composant sous la surface",
        "es": "un componente bajo la superficie",
        "ru": "подповерхностный компонент",
        "zh": "地表之下的组成部分",
    },
    "underground.term_title": {
        "ar": "مكوّن تحت السطح · {not_deciphered} · عمق {depth}",
        "en": "A subsurface component · {not_deciphered} · depth {depth}",
        "fr": "Un composant sous la surface · {not_deciphered} · profondeur {depth}",
        "es": "Un componente bajo la superficie · {not_deciphered} · profundidad {depth}",
        "ru": "Подповерхностный компонент · {not_deciphered} · глубина {depth}",
        "zh": "地表之下的组成部分 · {not_deciphered} · 深度 {depth}",
    },
    "underground.term_tip": {
        "ar": "مكوّن تحت السطح ({id}) — {not_deciphered} · عمق {depth} · قاموس {known} من 100 معروف ({deciphered} من {terms})",
        "en": "A subsurface component ({id}) — {not_deciphered} · depth {depth} · {known} of 100 known ({deciphered} of {terms})",
        "fr": "Un composant sous la surface ({id}) — {not_deciphered} · profondeur {depth} · {known} sur 100 connu ({deciphered} sur {terms})",
        "es": "Un componente bajo la superficie ({id}) — {not_deciphered} · profundidad {depth} · {known} de 100 conocido ({deciphered} de {terms})",
        "ru": "Подповерхностный компонент ({id}) — {not_deciphered} · глубина {depth} · {known} из 100 известно ({deciphered} из {terms})",
        "zh": "地表之下的组成部分（{id}）—— {not_deciphered} · 深度 {depth} · 100 个中已知 {known}（{terms} 个中 {deciphered} 个）",
    },
    # the notice a page without </body> gets instead of the panel
    "page.panel_missing": {
        "ar": "لوحة التحكم ما اتحمّلتش: الصفحة مالهاش {tag}.",
        "en": "The control panel did not load: the page has no {tag}.",
        "fr": "Le panneau de contrôle n'a pas chargé : la page n'a pas de {tag}.",
        "es": "El panel de control no cargó: la página no tiene {tag}.",
        "ru": "Панель управления не загрузилась: на странице нет {tag}.",
        "zh": "控制面板未能加载：页面没有 {tag}。",
    },
}

# The Arabic map the payload has always carried, one string per key. Kept as its own
# name because the older code and tests read `LABELS[key]`; the translations live in
# TEXT, and the view gets all six languages from `payload()`.
LABELS = {key: row[DEFAULT_LANGUAGE] for key, row in TEXT.items()}

# A missing key is logged once per (key, language): a page that asks for the same
# absent text on every render would otherwise fill the log with one line per frame.
_MISSING_SEEN = set()


def _log(message):
    sys.stderr.write("[i18n] %s\n" % message)
    sys.stderr.flush()


def text(key, language=DEFAULT_LANGUAGE):
    """The key's text in `language`, falling back to English, and never an empty string.

    A key missing from `language` is a gap in the dictionary, not a licence to show
    nothing: the reader gets the English text, and the gap is written to the log once so
    it can be found and filled. A key missing from the dictionary itself is logged the
    same way and comes back as the key, which is visible and harmless rather than blank.
    """
    row = TEXT.get(key)
    if row is None:
        if key not in _MISSING_SEEN:
            _MISSING_SEEN.add(key)
            _log("no such key: %r" % key)
        return key
    value = row.get(language)
    if value:
        return value
    fallback = row.get(FALLBACK_LANGUAGE)
    token = (key, language)
    if token not in _MISSING_SEEN:
        _MISSING_SEEN.add(token)
        _log("missing %r in %r: fell back to %r" % (key, language, FALLBACK_LANGUAGE))
    return fallback or key


def rtl(language):
    """Is this language written right to left?"""
    return language in RTL_LANGUAGES


def languages():
    """The languages, in the order the picker shows them."""
    return list(LANGUAGES)


def payload():
    """What the view needs to speak any of the six: the list, the direction, the catalog.

    The catalog is per language, and every value in it is a non-empty string: a missing
    entry is filled from English here, through `text()`, which also logs it. The view
    keeps the same fallback as a guard, but a payload that needed it is a gap the test
    has already failed on.
    """
    return {
        "languages": languages(),
        "default": DEFAULT_LANGUAGE,
        "fallback": FALLBACK_LANGUAGE,
        "rtl": list(RTL_LANGUAGES),
        "catalog": {
            language: {key: text(key, language) for key in TEXT}
            for language in LANGUAGES
        },
    }

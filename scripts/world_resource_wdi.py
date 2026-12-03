"""World Bank natural-resource indicator definitions and snapshot groups."""

_RESOURCE_WDI_GROUPS = {
    'rents': [
        ('total-natural-resource-rents', 'resources', '自然資源租值總額', 'NY.GDP.TOTL.RT.ZS', '佔 GDP %', '世銀估算原油、天然氣、硬煤和軟煤、指定礦產及林木的租值總和。租值反映資源生產價值扣除相關成本後的回報。'),
        ('oil-rents', 'resources', '石油租值', 'NY.GDP.PETR.RT.ZS', '佔 GDP %', '以地區價格估算的原油產值扣除總生產成本，再除以 GDP。'),
        ('natural-gas-rents', 'resources', '天然氣租值', 'NY.GDP.NGAS.RT.ZS', '佔 GDP %', '以地區價格估算的天然氣產值扣除總生產成本，再除以 GDP。'),
        ('coal-rents', 'resources', '煤炭租值', 'NY.GDP.COAL.RT.ZS', '佔 GDP %', '以世界價格估算的硬煤及軟煤產值扣除總生產成本，再除以 GDP。'),
        ('mineral-rents', 'resources', '礦產租值', 'NY.GDP.MINR.RT.ZS', '佔 GDP %', '世銀按世界價格及生產成本估算十類礦產，包括錫、金、鉛、鋅、鐵、銅、鎳、銀、鋁土礦及磷酸鹽。'),
        ('forest-rents', 'resources', '林木租值', 'NY.GDP.FRST.RT.ZS', '佔 GDP %', '以圓木採伐量乘以地區價格和租值率估算，再除以 GDP。'),
        ('natural-resource-depletion', 'resources', '自然資源耗減', 'NY.ADJ.DRES.GN.ZS', '佔 GNI %', '按世銀調整後儲蓄方法估算能源、礦產和森林資源耗減的貨幣價值。分母為國民總收入。'),
    ],
    'land-water': [
        ('renewable-freshwater', 'resources', '境內可再生淡水資源總量', 'ER.H2O.INTR.K3', '十億立方米', 'FAO 估算由境內降水形成的河流徑流和地下水可再生流量，以長期年平均表示。'),
        ('renewable-freshwater-per-capita', 'resources', '人均境內可再生淡水資源', 'ER.H2O.INTR.PC', '立方米／人', '以境內可再生淡水的長期年平均流量除以世銀估算人口。人均值亦會隨人口改變。'),
        ('freshwater-withdrawals', 'resources', '全年淡水取用總量', 'ER.H2O.FWTL.K3', '十億立方米', '按全年農業、工業及生活等取用量計算。在淡化水用量較大的地方亦計入其用量。'),
        ('arable-land-share', 'resources', '耕地面積比例', 'AG.LND.ARBL.ZS', '佔土地面積 %', '按 FAO 定義計入臨時作物用地、臨時草地、菜園及暫時休耕地。同一地塊一年種植兩造只計一次。'),
        ('irrigated-agricultural-land', 'resources', '灌溉農地比例', 'AG.LND.IRIG.AG.ZS', '佔農業用地 %', '以有供水安排的農地計算，包括受控淹灌地區。'),
    ],
    'fisheries': [
        ('capture-fisheries', 'resources', '捕撈漁業產量', 'ER.FSH.CAPT.MT', '公噸', 'FAO 統計按經濟體記錄的漁獲卸岸量，包括商業、工業、康樂及維生捕撈。'),
        ('aquaculture-production', 'resources', '水產養殖產量', 'ER.FSH.AQUA.MT', '公噸', 'FAO 統計供最終消費收成的養殖產量，包括魚類、軟體動物、甲殼類及水生植物。'),
    ],
    'water-use': [
        ('agricultural-freshwater-withdrawal-share', 'resources', '農業淡水取用比例',
         'ER.H2O.FWAG.ZS', '佔淡水取用總量 %', '農作物灌溉及畜牧業取用量佔全年淡水取用總量的比例。'),
        ('domestic-freshwater-withdrawal-share', 'resources', '生活淡水取用比例',
         'ER.H2O.FWDM.ZS', '佔淡水取用總量 %', '飲用、市政供水、公共服務、商業及住戶取用量佔全年淡水取用總量的比例。'),
        ('industrial-freshwater-withdrawal-share', 'resources', '工業淡水取用比例',
         'ER.H2O.FWIN.ZS', '佔淡水取用總量 %', '直接工業取用量佔全年淡水取用總量的比例，包括火力發電廠的冷卻用水。'),
    ],
}
RESOURCE_WDI_SPECS = [spec for specs in _RESOURCE_WDI_GROUPS.values() for spec in specs]
RESOURCE_WDI_GROUP_BY_ID = {spec[0]: group for group, specs in _RESOURCE_WDI_GROUPS.items() for spec in specs}

RESOURCE_WDI_UNITS = {
    '佔 GDP %': '(% of GDP)',
    '佔 GNI %': '(% of GNI)',
    '十億立方米': '(billion cubic meters)',
    '立方米／人': '(cubic meters)',
    '佔土地面積 %': '(% of land area)',
    '佔農業用地 %': '(% of total agricultural land)',
    '公噸': '(metric tons)',
    '佔淡水取用總量 %': '(% of total freshwater withdrawal)',
}

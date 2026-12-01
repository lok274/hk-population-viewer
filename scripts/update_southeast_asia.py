"""Refresh WDI annual indicators for Southeast Asia's eleven countries."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/southeast-asia-snapshot.js'
PREFIX = 'export const southeastAsiaSnapshot = '
COUNTRIES = {'BN':'汶萊', 'KH':'柬埔寨', 'ID':'印尼', 'LA':'老撾', 'MY':'馬來西亞', 'MM':'緬甸', 'PH':'菲律賓', 'SG':'新加坡', 'TH':'泰國', 'TL':'東帝汶', 'VN':'越南'}
ISO3 = {'BN':'BRN','KH':'KHM','ID':'IDN','LA':'LAO','MY':'MYS','MM':'MMR','PH':'PHL','SG':'SGP','TH':'THA','TL':'TLS','VN':'VNM'}

# WDI codes are the API's identity; values may be country reports or international estimates.
# id, topic, label, WDI indicator, unit, explanation
SPECS = [
 ('population','population','年中人口','SP.POP.TOTL','人','年中實際居住人口估計，包括不同國籍；不是各國年終人口。'),
 ('pop-male','population','男性人口比例','SP.POP.TOTL.MA.ZS','%','年中男性人口佔總人口比例的國際估計。'),
 ('pop-female','population','女性人口比例','SP.POP.TOTL.FE.ZS','%','年中女性人口佔總人口比例的國際估計。'),
 ('pop-urban','population','城市人口比例','SP.URB.TOTL.IN.ZS','%','城市人口佔總人口，各國對城市的定義不盡相同。'),
 ('pop-growth','population','人口增長率','SP.POP.GROW','%','按前後兩年年中人口計算的指數增長率，與直接計算的簡單百分比增幅略有不同。'),
 ('age-young','population','0 至 14 歲人口比例','SP.POP.0014.TO.ZS','%','佔總人口比例，人口年齡估計可能與人口普查不同。'),
 ('age-older','population','65 歲或以上人口比例','SP.POP.65UP.TO.ZS','%','佔總人口比例；國際估計可能修訂。'),
 ('fertility','population','總和生育率','SP.DYN.TFRT.IN','每名女性子女數','按當年生育率推算，並非對個人預測。'),
 ('gdp','economy','現價 GDP','NY.GDP.MKTP.CD','美元','按現價及當年匯率換算；國家來源和世行估算混合。'),
 ('gdp-growth','economy','實質 GDP 增長','NY.GDP.MKTP.KD.ZG','%','WDI 按不變價格估算的年度增長；與現價增長不同。'),
 ('gdp-per-capita','economy','人均現價 GDP','NY.GDP.PCAP.CD','美元／人','GDP 除以年中人口；不是個人收入。'),
 ('inflation','prices','消費物價按年變動','FP.CPI.TOTL.ZG','%','各國消費物價指數的年度變動；籃子和方法可能不同。'),
 ('cpi-index','prices','消費物價年度指數','FP.CPI.TOTL','2010 年 = 100','世界銀行 WDI 轉載 IMF 的年度消費物價指數，2010 年為 100；各國消費籃子及口徑可能不同。'),
 ('unemployment','labour','失業率（ILO 模型估計）','SL.UEM.TOTL.ZS','%','國際勞工組織模型估計，分母為勞動人口，不等同各國調查公布值。'),
 ('unemployment-female','labour','女性失業率（ILO 模型估計）','SL.UEM.TOTL.FE.ZS','%','按女性勞動人口計算的國際勞工組織模型估計。'),
 ('unemployment-youth','labour','青年失業率（ILO 模型估計）','SL.UEM.1524.ZS','%','15 至 24 歲失業人士佔同齡勞動人口比例的模型估計，不是全部青年比例。'),
 ('participation','labour','勞動參與率（ILO 模型估計）','SL.TLF.CACT.ZS','%','15 歲或以上勞動人口佔同年齡人口比例，為 ILO 模型估計。'),
 ('gini','living','收入或消費堅尼指數','SI.POV.GINI','0–100','收入或消費分布；各國調查、年份及指標基礎有差異。'),
 ('household-consumption','living','住戶及非牟利機構消費','NE.CON.PRVT.CD','美元','年度現價美元，可能包括服務住戶的非牟利機構；不是住戶收入。'),
 ('primary-enrolment','education','小學入學總比率','SE.PRM.ENRR','%','所有年齡的小學在學人數佔官方小學學齡人口，故可超過 100%。'),
 ('secondary-enrolment','education','中學入學總比率','SE.SEC.ENRR','%','所有年齡的中學在學人數佔官方中學學齡人口，故可超過 100%。'),
 ('tertiary-enrolment','education','高等教育入學總比率','SE.TER.ENRR','%','所有年齡高等教育在學人數佔對應年齡人口，故可超過 100%。'),
 ('life-expectancy','health','出生時預期壽命','SP.DYN.LE00.IN','歲','依該年死亡率推算，不是個人壽命預測。'),
 ('infant-mortality','health','嬰兒死亡率','SP.DYN.IMRT.IN','每千名活產嬰兒','每千名活產嬰兒的一歲前死亡估計；不同年份可能重估。'),
 ('health-spending','health','經常醫療開支','SH.XPD.CHEX.GD.ZS','佔 GDP %','世界衛生組織估計的醫療服務及用品經常開支；包括公共和私人支出，排除資本投資。'),
 ('doctors','health','醫生人數','SH.MED.PHYS.ZS','每千人','醫生人數按人口計算；各國統計範圍可能不同。'),
 ('sanitation','living','安全管理衛生設施','SH.STA.SMSS.ZS','%','使用安全管理衛生設施的人口比例，屬國際機構估計。'),
 ('water','living','安全管理飲用水','SH.H2O.SMDW.ZS','%','使用安全管理飲用水服務的人口比例，屬國際機構估計。'),
 ('emissions','environment','溫室氣體排放','EN.GHG.ALL.MT.CE.AR5','百萬噸二氧化碳當量','依 IPCC 第五次評估報告換算的總排放估計，不包括土地利用、土地利用變化及林業。'),
 ('forest','environment','森林面積比例','AG.LND.FRST.ZS','佔土地面積 %','森林面積佔土地面積比例；依國際森林資源評估定義。'),
 ('renewable','energy','可再生能源消費比例','EG.FEC.RNEW.ZS','%','佔最終能源消費比例，不等同可再生能源發電比例。'),
 ('electricity','energy','能使用電力人口','EG.ELC.ACCS.ZS','%','能使用電力的人口比例，包含模型估計。'),
 ('internet','technology','個人使用互聯網','IT.NET.USER.ZS','%','過去三個月在任何地點使用互聯網的個人比例；不是住戶接駁率。'),
 ('rd','technology','研發支出','GB.XPD.RSDV.GD.ZS','佔 GDP %','國內研發總支出佔 GDP，國際來源及調查年份各異。'),
 ('agriculture','industry','農林漁業增加值','NV.AGR.TOTL.ZS','佔 GDP %','ISIC 01–03 行業增加值；不同國家可能有覆蓋及分母差異。'),
 ('industry','industry','工業增加值','NV.IND.TOTL.ZS','佔 GDP %','包含製造、採礦、公用事業及建造；不是企業營業額。'),
 ('manufacturing','industry','其中：製造業增加值','NV.IND.MANF.ZS','佔 GDP %','製造業為工業的子項，不能與工業總額相加。'),
 ('services','industry','服務業增加值','NV.SRV.TOTL.ZS','佔 GDP %','服務行業增加值，依國民帳戶統計，不是服務出口。'),
 ('trade','economy','進出口總額','NE.TRD.GNFS.ZS','佔 GDP %','商品及服務進出口之和佔 GDP，不是貿易差額。'),
 ('exports','economy','商品及服務出口','NE.EXP.GNFS.CD','美元','國民帳戶現價美元出口，不是企業銷售額。'),
 ('imports','economy','商品及服務進口','NE.IMP.GNFS.CD','美元','國民帳戶現價美元進口，不是貿易差額。'),
 ('fdi','economy','外國直接投資淨流入','BX.KLT.DINV.CD.WD','美元','國際收支口徑的外國直接投資淨流入，可能為負值；不是投資存量。'),
 ('fiscal-revenue','fiscal','政府收入（不含贈款）','GC.REV.XGRT.GD.ZS','佔 GDP %','政府收入不包括贈款；政府層級和統計年度須參閱元資料及各國原始資料。'),
 ('fiscal-expense','fiscal','政府經常開支','GC.XPN.TOTL.GD.ZS','佔 GDP %','政府因交易而令淨值減少的開支，不包括非金融資產購置；各國財政口徑和覆蓋範圍可能不同。'),
 ('fiscal-debt','fiscal','中央政府總債務','GC.DOD.TOTL.GD.ZS','佔 GDP %','中央政府債務總額，不等同一般政府或公共部門總債務。'),
 ('jobs-agriculture','industry','農林漁業就業比例（ILO 模型估計）','SL.AGR.EMPL.ZS','%','農林漁業佔總就業的國際勞工組織模型估計；並非各國調查原值。'),
 ('jobs-industry','industry','工業就業比例（ILO 模型估計）','SL.IND.EMPL.ZS','%','工業佔總就業的國際勞工組織模型估計，涵蓋建造業。'),
 ('jobs-services','industry','服務業就業比例（ILO 模型估計）','SL.SRV.EMPL.ZS','%','服務業佔總就業的國際勞工組織模型估計。'),
 ('gdp-ppp','economy','購買力平價人均 GDP','NY.GDP.PCAP.PP.CD','現價國際元／人','按購買力平價換算的人均 GDP，不是個人收入；現價國際元不同年份不可直接當作實質增長。'),
 ('gdp-per-capita-growth','economy','人均實質 GDP 按年增長','NY.GDP.PCAP.KD.ZG','%','按不變價格計算的人均 GDP 年度增長，不是個人收入增長。'),
 ('investment','economy','固定資本形成總額','NE.GDI.FTOT.ZS','佔 GDP %','包括廠房、機器及住宅等固定資產投資，不等於外國直接投資。'),
 ('remittances','economy','個人匯款收入','BX.TRF.PWKR.DT.GD.ZS','佔 GDP %','包括個人轉移及僱員報酬，是流入而不是匯出金額。'),
 ('tax-revenue','fiscal','稅收','GC.TAX.TOTL.GD.ZS','佔 GDP %','政府強制徵收且非直接對價的款項；各國政府層級及期間須核對。'),
 ('labour-productivity','industry','每名就業者實質 GDP','SL.GDP.PCAP.EM.KD','2021 年不變購買力平價國際元／人','GDP 除以總就業人數，並非每小時產出或工資。'),
 ('manufacturing-growth','industry','製造業實質增加值增長','NV.IND.MANF.KD.ZG','%','製造業增加值按不變價格相對上年增長；不是企業收入增長。'),
 ('vulnerable-employment','labour','脆弱就業比例（ILO 模型估計）','SL.EMP.VULN.ZS','%','自營及協助家庭工作的就業者佔總就業比例；不等同非正式就業。'),
 ('employees','labour','受僱人士佔就業比例（ILO 模型估計）','SL.EMP.WORK.ZS','%','領取工資或薪金的僱員佔總就業比例，不是平均薪金。'),
 ('participation-female','labour','女性勞動參與率（ILO 模型估計）','SL.TLF.CACT.FE.ZS','%','15 歲或以上女性勞動人口佔同齡女性人口的比例。'),
 ('poverty-international','living','國際貧窮線以下人口','SI.POV.DDAY','%','按 2021 年購買力平價每日 3 美元國際線計算；與各國本地貧窮線不同。'),
 ('poverty-national','living','本地貧窮線以下人口','SI.POV.NAHC','%','各國按自身貧窮線及調查估算；標準不同，不宜直接跨國排名。'),
 ('health-out-of-pocket','health','自付醫療開支佔經常醫療開支','SH.XPD.OOPC.CH.ZS','%','分母是全國經常醫療開支，不是住戶收入或消費；不等於陷入醫療財困的人口比例。'),
 ('nurses','health','護士及助產士','SH.MED.NUMW.P3','每千人','按人口計算的護士及助產士人數；各國登記及統計範圍可能不同。'),
 ('under-five-mortality','health','五歲以下死亡率','SH.DYN.MORT','每千名活產嬰兒','依當年年齡別死亡率估算嬰兒在五歲前死亡的概率。'),
 ('maternal-mortality','health','孕產婦死亡率（模型估計）','SH.STA.MMRT','每十萬名活產嬰兒','懷孕或妊娠終止 42 日內與妊娠相關死亡的國際模型估計。'),
 ('life-expectancy-female','health','女性出生時預期壽命','SP.DYN.LE00.FE.IN','歲','依該年女性死亡率估算，並非個人壽命預測。'),
 ('primary-completion-proxy','education','小學最後年級新入學總比率','SE.PRM.CMPT.ZS','%','不論年齡的小學最後年級新入學人數佔相應年齡人口；為小學完成的代理指標，不等於實際畢業率，可超過 100%。'),
 ('lower-secondary-completion-proxy','education','初中最後年級新入學總比率','SE.SEC.CMPT.LO.ZS','%','最後年級新入學人數佔相應年齡人口；為完成的代理指標，不等於實際畢業率，可超過 100%。'),
 ('education-spending','education','政府教育開支','SE.XPD.TOTL.GD.ZS','佔 GDP %','一般政府教育經常及資本開支和轉移，包含國際資金來源；不同國家範圍可能不同。'),
 ('birth-rate','population','粗出生率','SP.DYN.CBRT.IN','每千人','每年活產嬰兒數相對年中人口；與總和生育率不同。'),
 ('death-rate','population','粗死亡率','SP.DYN.CDRT.IN','每千人','每年死亡人數相對年中人口；年齡結構會影響跨國比較。'),
 ('old-age-dependency','population','老年人口撫養比','SP.POP.DPND.OL','每百名 15–64 歲人口','65 歲以上人口相對 15–64 歲人口；屬年齡結構比率，不是實際財務負擔。'),
 ('net-migration','population','淨移民','SM.POP.NETM','人','移入人數減移出人數的聯合國估計，包括公民及非公民；負數代表淨移出。'),
 ('migrant-stock','population','國際移民人數（年中）','SM.POP.TOTL','人','聯合國估計年中居於出生國以外的人數，包括難民。缺出生地資料時可按國籍估計，部分數字由較早資料外推。這是年中居住人數，與一年內的淨移民數有別。'),
 ('migrant-stock-share','population','國際移民佔人口比例','SM.POP.TOTL.ZS','%','聯合國公布的年中國際移民佔總人口比例，沿用同一來源的移民定義及估計方法。來源沒有估計的年份會標示缺數。'),
 ('young-age-dependency','population','0 至 14 歲人口撫養比','SP.POP.DPND.YG','每百名 15–64 歲人口','每 100 名 15 至 64 歲人口對應的 0 至 14 歲人數，為國際人口估計的年齡結構比率，不能用來衡量實際工作人口或家庭開支。'),
 ('urban-growth','population','城市人口增長率','SP.URB.GROW','%','按前後兩年年中城市人口計算的指數增長率；各國對城市定義不同。'),
 ('pm25','environment','PM2.5 人口加權平均暴露','EN.ATM.PM25.MC.M3','微克／立方米','人口加權的全年室外細懸浮粒子暴露，為 IHME 全球疾病負擔研究估計，並非每個國家的直接量度。'),
 ('renewable-electricity','energy','可再生能源發電比例','EG.ELC.RNEW.ZS','佔總發電量 %','可再生電力佔總發電量，包括水力；與全部最終能源消費比例不同。'),
 ('fossil-electricity','energy','油、氣及煤發電比例','EG.ELC.FOSL.ZS','佔總發電量 %','以石油、天然氣及煤為來源的發電量比例，不等同全部化石能源消費。'),
 ('net-energy-imports','energy','能源淨進口','EG.IMP.CONS.ZS','佔能源使用 %','能源進口減出口後佔能源使用比例；負數表示淨出口，不等同總進口依賴。'),
 ('emissions-per-capita','environment','人均溫室氣體排放','EN.GHG.ALL.PC.CE.AR5','每人噸二氧化碳當量','把按 IPCC 第五次評估報告換算的年度排放估計除以人口，排除土地利用、土地利用變化及林業。'),
 ('co2-emissions','environment','二氧化碳排放','EN.GHG.CO2.MT.CE.AR5','百萬噸二氧化碳當量','EDGAR 年度估計，涵蓋能源、工業、農業及廢物，排除土地利用、土地利用變化及林業。'),
 ('methane-emissions','environment','甲烷排放','EN.GHG.CH4.MT.CE.AR5','百萬噸二氧化碳當量','按 IPCC 第五次評估報告把甲烷換算成二氧化碳當量的年度估計，排除土地利用、土地利用變化及林業。'),
 ('power-heat-co2','environment','發電及供熱的二氧化碳排放','EN.GHG.CO2.PI.MT.CE.AR5','百萬噸二氧化碳當量','EDGAR 年度估計，涵蓋發電及供熱。此數值屬二氧化碳排放的子項。'),
 ('clean-cooking','energy','主要以清潔燃料或技術煮食的人口','EG.CFT.ACCS.ZS','佔人口 %','以住戶調查等資料作模型估計，分母為總人口。按世界衞生組織指引，煤油不列作清潔燃料。'),
 ('clean-cooking-rural','energy','鄉郊主要以清潔燃料或技術煮食的人口','EG.CFT.ACCS.RU.ZS','佔鄉郊人口 %','分母為鄉郊人口，按住戶調查等資料估計。煤油不列作清潔燃料；來源仍可能為全數人口列為城市的地方提供模型估計。'),
 ('clean-cooking-urban','energy','城市主要以清潔燃料或技術煮食的人口','EG.CFT.ACCS.UR.ZS','佔城市人口 %','分母為城市人口，按住戶調查等資料估計。煤油不列作清潔燃料；各地城鄉劃分有別。'),
 ('primary-energy-intensity','energy','一次能源強度','EG.EGY.PRIM.PP.KD','每 2021 年購買力平價國際元 GDP 的兆焦耳','一次能源供應除以按 2021 年購買力平價計算的 GDP。數字受產業結構及用能效率等因素影響。'),
 ('electricity-consumption-per-capita','energy','人均用電量','EG.USE.ELEC.KH.PC','每人千瓦時','國際能源署電力消耗量除以人口，扣除輸送、配電和轉換損耗及電廠自用，涵蓋全經濟用電。'),
 ('broadband','technology','固定寬頻訂戶','IT.NET.BBND.P2','每百人訂戶數','固定寬頻訂閱數按人口計算，不等同個人上網比例。'),
 ('resident-patents','technology','居民專利申請','IP.PAT.RESD','宗','本國居民提出的專利申請數，並非獲批專利；各國申請制度不同。'),
 ('trade-food','economy','食品及飲品等商品出口比例','TX.VAL.FOOD.ZS.UN','佔商品出口 %','SITC Rev. 3 食品、活牲畜、飲品、煙草、植物油及油籽等佔商品出口；不包括服務出口。'),
 ('trade-fuel','economy','燃料商品出口比例','TX.VAL.FUEL.ZS.UN','佔商品出口 %','礦物燃料、潤滑油及相關產品佔商品出口，不包括服務出口。'),
 ('trade-manufactures','economy','製成品商品出口比例','TX.VAL.MANF.ZS.UN','佔商品出口 %','化學品、機械及其他製成品等佔商品出口；高科技製成品是其中部分，不能相加。'),
 ('trade-agri-raw','economy','農業原材料商品出口比例','TX.VAL.AGRI.ZS.UN','佔商品出口 %','非食用農業原材料的 SITC 類別，不是所有農產品出口；不包括食品出口。'),
 ('trade-ores-metals','economy','礦石及金屬商品出口比例','TX.VAL.MMTL.ZS.UN','佔商品出口 %','礦石、部分礦物及非鐵金屬佔商品出口；按 SITC Rev. 3 分類。'),
 ('trade-high-tech-share','economy','高科技產品出口比例','TX.VAL.TECH.MF.ZS','佔製成品出口 %','航空、電腦、藥物等研發密集產品；分母是製成品出口，不是全部商品出口。'),
 ('trade-high-tech-value','economy','高科技產品出口額','TX.VAL.TECH.CD','現價美元','高科技產品出口額，類別依國際產品分類；現價金額未扣除物價變動。'),
 ('trade-services-value','economy','服務出口額（國際收支口徑）','BX.GSR.NFSV.CD','現價美元','居民向非居民提供服務的出口額；與國民帳戶商品及服務出口總額口徑不同。'),
 ('trade-services-transport','economy','運輸服務出口比例','BX.GSR.TRAN.ZS','佔服務出口 %','國際收支口徑的運輸、相關輔助及郵政快遞服務；部分通訊類服務分類可能重疊，不能機械相加。'),
 ('trade-services-travel','economy','旅行服務出口比例','BX.GSR.TRVL.ZS','佔服務出口 %','國際收支口徑，反映非居民旅客在本地取得的商品及服務；不是旅客人數。'),
 ('trade-services-ict','economy','資訊及通訊服務出口比例','BX.GSR.CCIS.ZS','佔服務出口 %','包括電腦、通訊及資訊服務，分母為服務出口；定義可能與其他服務分類重疊。'),
 ('new-company-registrations','industry','新註冊有限責任公司','IC.BUS.NREG','間','當年新登記的有限責任公司或相等法律形式的企業數量。'),
 ('new-company-density','industry','新註冊有限責任公司密度','IC.BUS.NDNS.ZS','每千名 15–64 歲人口','以當年新登記的有限責任公司或相等法律形式的企業數量計算。各國登記程序與涵蓋範圍有別。'),
]


def request(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent':'regional-statistics-dashboard/1.0','Accept':'application/json'}), timeout=60) as response:
                return json.load(response)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def response_pair(obj, source=False):
    if not isinstance(obj,list) or len(obj)!=2 or not isinstance(obj[0],dict) or not isinstance(obj[1],list):
        raise ValueError('Invalid WDI response')
    meta, records = obj
    if meta.get('page') != 1 or meta.get('pages') != 1 or meta.get('total') != len(records):
        raise ValueError('Incomplete or paginated WDI response')
    if source and (str(meta.get('sourceid')) != '2' or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(meta.get('lastupdated','')))):
        raise ValueError('Invalid WDI database identity or update date')
    return meta,records


def fetch(spec):
    key,topic,label,code,unit,description = spec
    _,meta = response_pair(request(f'https://api.worldbank.org/v2/indicator/{code}?format=json'))
    if len(meta)!=1 or meta[0].get('id')!=code or str(meta[0].get('source',{}).get('id'))!='2':
        raise ValueError('Unexpected indicator identity or source')
    note, organisation = meta[0].get('sourceNote'),meta[0].get('sourceOrganization')
    if not isinstance(note,str) or not note.strip() or not isinstance(organisation,str) or not organisation.strip():
        raise ValueError('Missing indicator definition or source organisation')
    year=date.today().year
    query=urlencode({'format':'json','per_page':1000,'source':2,'date':f'{year-20}:{year}','footnote':'y'})
    url=f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES)}/indicator/{code}?{query}"
    data_meta,records=response_pair(request(url),source=True)
    points={country:{} for country in COUNTRIES}
    for row in records:
        if not isinstance(row,dict) or row.get('indicator',{}).get('id')!=code:
            raise ValueError('Unexpected indicator data')
        country=row.get('country',{}).get('id'); period=row.get('date'); value=row.get('value'); status=row.get('obs_status'); footnote=row.get('footnote')
        if country not in COUNTRIES or row.get('countryiso3code')!=ISO3[country] or not isinstance(period,str) or not re.fullmatch(r'\d{4}',period) or not year-20<=int(period)<=year:
            raise ValueError('Unexpected country or period')
        if period in points[country] or (value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value))) or not isinstance(status,str) or len(status)>80 or not isinstance(footnote,str) or len(footnote)>10000:
            raise ValueError('Duplicate or invalid observation')
        if value is not None and value < 0 and key not in ('pop-growth','gdp-growth','inflation','fdi','gdp-per-capita-growth','manufacturing-growth','net-migration','urban-growth','net-energy-imports'):
            raise ValueError('Unexpected negative value')
        points[country][period]=[period,value,status,footnote]
    if any(not rows for rows in points.values()):
        raise ValueError('A requested country is missing from WDI response')
    dates=[int(p) for rows in points.values() for p,row in rows.items() if row[1] is not None]
    if not dates:
        raise ValueError('No available observations for any country')
    latest=max(dates)
    periods=[str(p) for p in range(latest-9,latest+1)]
    data={country:[rows.get(p,[p,None,'','']) for p in periods] for country,rows in points.items()}
    return {'id':key,'topic':topic,'label':label,'indicator':code,'unit':unit,'description':description,'frequency':'A','source':f'https://data.worldbank.org/indicator/{code}','sourceNote':note,'sourceOrganization':organisation,'databaseUpdatedAt':data_meta['lastupdated'],'data':data}


def read_snapshot():
    if not TARGET.exists(): return {'checkedAt':'','countries':COUNTRIES,'series':{}}
    raw=TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'): raise ValueError('Invalid snapshot format')
    obj=json.loads(raw[len(PREFIX):-1])
    if obj.get('countries')!=COUNTRIES or not isinstance(obj.get('series'),dict): raise ValueError('Invalid snapshot countries or series')
    return obj


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
    old=read_snapshot(); previous=old['series']; result=dict(previous); errors=[]; source_versions=set()
    def attempt(spec):
        try: return spec,fetch(spec),None
        except Exception as error: return spec,None,str(error)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for spec,item,error in pool.map(attempt,SPECS):
            key=spec[0]; before=previous.get(key)
            if error:
                errors.append(key); print(f'{key}: {error}',file=sys.stderr); continue
            source_versions.add(item['databaseUpdatedAt'])
            if before:
                if before.get('indicator')!=item['indicator']:
                    errors.append(key); print(f'{key}: indicator identity changed',file=sys.stderr); continue
                previous_end=max(row[0] for rows in before['data'].values() for row in rows)
                incoming_end=max(row[0] for rows in item['data'].values() for row in rows)
                if incoming_end < previous_end:
                    errors.append(key); print(f'{key}: observation window regressed; retaining prior series',file=sys.stderr); continue
                regressed=[]
                for country in COUNTRIES:
                    new={row[0]:row for row in item['data'][country]}
                    # WDI provides no reason for null; retain the series on unexplained loss.
                    if any(row[1] is not None and row[0] in new and new[row[0]][1] is None for row in before['data'][country]):
                        regressed.append(country)
                if regressed:
                    errors.append(key); result[key]=before
                    print(f"{key}: published values disappeared for {', '.join(regressed)}; retaining prior series",file=sys.stderr)
                    continue
            result[key]=item
            print(f"{key}: {sum(any(row[1] is not None for row in rows) for rows in item['data'].values())}/11 countries")
    if len(source_versions)>1:
        raise ValueError('WDI database was updated during download; refusing mixed source versions')
    missing=[spec[0] for spec in SPECS if spec[0] not in result]
    if missing: raise ValueError('Missing configured series: '+', '.join(missing))
    result={spec[0]:result[spec[0]] for spec in SPECS}
    changed=result!=previous
    if changed and args.write:
        TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'countries':COUNTRIES,'series':result},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print(f'Southeast Asia refresh failed: {error}',file=sys.stderr); sys.exit(1)

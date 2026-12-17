"""Generate EU4Rework's 28 new monuments, their GFX sprite definitions and zh localisation.

Every new monument:
  * is placed on a vanilla province verified not used by any vanilla 01_monuments entry
    and not used by another new monument (asserted below);
  * reuses an existing .dds texture from the vanilla gfx/interface/great_projects folder
    (existence asserted at generation time);
  * has all four tiers T0..T3 with clearly increasing country/province modifiers.

Run:
  python tools/build_new_monuments.py
"""

from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import eu4r_gp_lib as lib  # noqa: E402

GAME_DIR = lib.GAME_DIR
TEX_DIR = GAME_DIR / "gfx" / "interface" / "great_projects"
VANILLA_MON = GAME_DIR / "common" / "great_projects" / "01_monuments.txt"
VANILLA_USED = {m["start"] for m in lib.parse_monuments(VANILLA_MON)}
TARGET_MON = ROOT / "source" / "common" / "great_projects" / "eu4r_new_monuments.txt"
TARGET_GFX = ROOT / "source" / "interface" / "eu4r_monuments.gfx"
TARGET_LOC = ROOT / "source" / "localisation" / "eu4r_monuments_l_english.yml"


def c(key: str, *vals: str) -> tuple[str, tuple[str, str, str, str]]:
    return key, tuple(vals)


# Each entry:
# id, start, date, build_cost, build_months, texture_name, Chinese name, Chinese desc,
# country_modifiers [(key, (t0,t1,t2,t3))], province_modifiers [(key, (t0,t1,t2,t3))]
DATA = [
    {
        "id": "eu4r_warsaw_royal_castle", "start": 257, "date": "1596.01.01", "cost": 500, "months": 120,
        "tex": "great_project_royal_palace_caserta.dds",
        "name": "华沙皇家城堡",
        "desc": "波兰王室迁都华沙后，将这座始建于中世纪的城堡改建为文艺复兴风格的王宫。石砌宫墙内设议事厅、宝库与使节厅，成为波兰立陶宛联邦的行政中枢。",
        "country": [
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("governing_capacity_modifier", ("0.02", "0.03", "0.05", "0.08")),
            ("advisor_cost", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.10", "0.15", "0.25"))],
    },
    {
        "id": "eu4r_gniezno_cathedral", "start": 4526, "date": "1340.01.01", "cost": 500, "months": 120,
        "tex": "great_project_cologne_cathedral.dds",
        "name": "格涅兹诺大教堂",
        "desc": "格涅兹诺是波兰最古老的宗教首都，双塔哥特式大教堂内供奉圣阿达尔伯特遗骸。历代波兰国王在此加冕，主教座堂的钟声象征着王国与教会的古老联系。",
        "country": [
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("church_loyalty_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_danzig_crane_port", "start": 43, "date": "1444.01.01", "cost": 500, "months": 120,
        "tex": "great_project_belem_tower.dds",
        "name": "格但斯克起重机商港",
        "desc": "格但斯克的木制起重机临莫特瓦瓦河而立，以人力踏轮起吊货物，是汉萨同盟时代波罗的海最繁忙的粮食与木材转运枢纽。商船由此将波兰谷物运往低地国家。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.12")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.08")),
            ("global_sailors_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_vilnius_cathedral_university", "start": 272, "date": "1387.01.01", "cost": 500, "months": 120,
        "tex": "great_project_StBasil_cathedral.dds",
        "name": "维尔纽斯主教座堂与大学",
        "desc": "维尔纽斯主教座堂在立陶宛受洗后重建，融合哥特与巴洛克风格；耶稣会创办的维尔纽斯学院后来升格为大学，使这座波罗的海边城成为立陶宛大公国的学术与信仰中心。",
        "country": [
            ("advisor_cost", ("-0.02", "-0.03", "-0.05", "-0.08")),
            ("technology_cost", ("-0.01", "-0.02", "-0.03", "-0.05")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25"))],
    },
    {
        "id": "eu4r_lviv_old_town", "start": 2961, "date": "1356.01.01", "cost": 500, "months": 120,
        "tex": "great_project_prague.dds",
        "name": "利沃夫老城与亚美尼亚主教座堂",
        "desc": "利沃夫地处黑海与中欧商路交汇处，亚美尼亚主教座堂、拉丁大教堂与东正教堂共处一城。波兰、罗斯、亚美尼亚与犹太商人各行其道，使市场广场常年喧嚣。",
        "country": [
            ("trade_efficiency", ("0.02", "0.04", "0.06", "0.10")),
            ("tolerance_heretic", ("0.5", "0.75", "1", "1.5")),
            ("improve_relation_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("prestige", ("0.1", "0.2", "0.3", "0.4")),
        ],
        "province": [
            ("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2")),
            ("local_unrest", ("-1", "-1", "-2", "-2")),
        ],
    },
    {
        "id": "eu4r_uppsala_cathedral", "start": 1, "date": "1435.01.01", "cost": 500, "months": 120,
        "tex": "great_project_cologne_cathedral.dds",
        "name": "乌普萨拉大教堂",
        "desc": "乌普萨拉大教堂是北欧最古老的高大教堂之一，双塔直指天空，安葬着瑞典中世纪诸王与圣埃里克。大学设立后，这里成为瑞典宗教生活与王权加冕典礼的见证者。",
        "country": [
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("church_loyalty_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_nidaros_cathedral", "start": 20, "date": "1300.01.01", "cost": 500, "months": 120,
        "tex": "great_project_heddal_stave_church.dds",
        "name": "尼达洛斯主教座堂",
        "desc": "特隆赫姆的尼达洛斯主教座堂建于圣奥拉夫墓之上，是中世纪挪威的加冕教堂与朝圣终点，亦为北极圈内重要的大主教座堂。石雕圣徒与玫瑰窗见证着北欧基督教的成长。",
        "country": [
            ("religious_unity", ("0.05", "0.08", "0.12", "0.15")),
            ("tolerance_heretic", ("0.5", "0.75", "1", "1.5")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.06")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_kalmar_castle", "start": 3, "date": "1397.01.01", "cost": 500, "months": 120,
        "tex": "great_project_kronborg.dds",
        "name": "卡尔马城堡",
        "desc": "卡尔马城堡扼守卡尔马海峡，石墙与圆形塔楼曾在多次围城战中屹立不倒。一三九七年卡尔马联盟在此签订，丹麦、挪威与瑞典共戴一君，城堡既为行宫，也是北欧海防要塞。",
        "country": [
            ("land_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("army_tradition", ("0.1", "0.2", "0.3", "0.45")),
            ("naval_morale", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.5")),
            ("local_garrison_size", ("0.1", "0.15", "0.2", "0.3")),
        ],
    },
    {
        "id": "eu4r_turku_castle", "start": 28, "date": "1280.01.01", "cost": 500, "months": 120,
        "tex": "great_project_bran_castle.dds",
        "name": "图尔库城堡",
        "desc": "图尔库城堡坐落在芬兰奥拉河畔，是中世纪芬兰最重要的要塞与行政官邸。石砌主堡曾多次扩建，护着芬兰大公国的海疆，也见证了瑞典王国在波罗的海东岸的统治。",
        "country": [
            ("naval_morale", ("0.03", "0.05", "0.07", "0.1")),
            ("naval_forcelimit_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("trade_efficiency", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [("local_defensiveness", ("0.1", "0.2", "0.3", "0.45"))],
    },
    {
        "id": "eu4r_brno_spilberk", "start": 265, "date": "1270.01.01", "cost": 500, "months": 120,
        "tex": "great_project_Edinburgh.dds",
        "name": "布尔诺施皮尔贝格城堡",
        "desc": "施皮尔贝格城堡雄踞布尔诺山头，最初是摩拉维亚侯爵的城堡，后来成为奥匈边境的重要要塞。石墙与地牢曾关押多国囚徒，被称作「布尔诺的监狱」，同时也是摩拉维亚的军事支点。",
        "country": [
            ("garrison_size", ("0.05", "0.1", "0.15", "0.25")),
            ("land_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("stability_cost_modifier", ("-0.01", "-0.02", "-0.03", "-0.05")),
        ],
        "province": [
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.5")),
            ("local_unrest", ("-1", "-1", "-1", "-2")),
        ],
    },
    {
        "id": "eu4r_nuremberg_castle", "start": 67, "date": "1050.01.01", "cost": 500, "months": 120,
        "tex": "great_project_malbork_castle.dds",
        "name": "纽伦堡帝国城堡",
        "desc": "纽伦堡帝国城堡矗立在佩格尼茨河畔的山岩上，历代神圣罗马皇帝在此驻跸。城堡内藏帝国王冠与圣物，城市则是帝国自由市与工匠行会的聚集地，号称为「帝国宝箱」。",
        "country": [
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("land_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("advisor_cost", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("improve_relation_modifier", ("0.03", "0.05", "0.07", "0.1")),
        ],
        "province": [("local_defensiveness", ("0.1", "0.2", "0.3", "0.45"))],
    },
    {
        "id": "eu4r_lubeck_holstentor", "start": 45, "date": "1464.01.01", "cost": 500, "months": 120,
        "tex": "great_project_brandenburg_gate.dds",
        "name": "吕贝克霍尔斯坦门",
        "desc": "吕贝克是汉萨同盟的「同盟之母」，霍尔斯坦门作为西部门户，以砖砌哥特式双塔与陶饰拱门迎接四方商旅。城门既是防御工事，也是自由市财富与自治特权的象征。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.12")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.08")),
            ("global_sailors_modifier", ("0.05", "0.08", "0.12", "0.15")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_pozsony_st_martin", "start": 1772, "date": "1452.01.01", "cost": 500, "months": 120,
        "tex": "great_project_notre_dame.dds",
        "name": "波宗索尼圣马丁加冕大教堂",
        "desc": "波宗索尼（普莱斯堡）的圣马丁大教堂位于多瑙河畔山丘脚下，奥斯曼占领布达之后，匈牙利王国议会与加冕典礼移驻此地。教堂的哥特式高坛与地下墓室保存着匈牙利王国的法统记忆。",
        "country": [
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("improve_relation_modifier", ("0.03", "0.05", "0.08", "0.1")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_bukhara_kalan", "start": 442, "date": "1127.01.01", "cost": 500, "months": 120,
        "tex": "great_project_registan_square.dds",
        "name": "布哈拉卡扬宣礼塔与清真寺",
        "desc": "布哈拉的卡扬宣礼塔与聚礼清真寺是河中地区伊斯兰建筑的杰作。高耸的砖塔以几何纹样装饰，被称作「死亡之塔」，塔下清真寺的蓝色穹顶至今仍统领着布哈拉的天际线。",
        "country": [
            ("monthly_piety_accelerator", ("0.001", "0.0015", "0.002", "0.003")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("trade_efficiency", ("0.02", "0.03", "0.05", "0.08")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
        ],
        "province": [
            ("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2")),
            ("province_trade_power_value", ("5", "10", "15", "20")),
        ],
    },
    {
        "id": "eu4r_herat_friday_mosque", "start": 446, "date": "1200.01.01", "cost": 500, "months": 120,
        "tex": "great_project_baiturrahman_grand_mosque.dds",
        "name": "赫拉特星期五清真寺",
        "desc": "赫拉特聚礼清真寺的历史可追溯至帖木儿时代的扩建，寺内镶嵌着蓝白与金色釉面琉璃砖，庭院可容纳数万信徒。它既是呼罗珊的艺术瑰宝，也是丝绸之路商队祈愿与议价的中心。",
        "country": [
            ("monthly_piety_accelerator", ("0.001", "0.0015", "0.002", "0.003")),
            ("tolerance_heretic", ("0.5", "0.75", "1", "1.5")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25"))],
    },
    {
        "id": "eu4r_merv_caravanserai", "start": 445, "date": "1200.01.01", "cost": 500, "months": 120,
        "tex": "great_project_ait_benhaddou.dds",
        "name": "梅尔夫古商队驿站",
        "desc": "梅尔夫绿洲是丝路进入呼罗珊的大门，商队客栈与土坯围墙环抱着水井与粮仓。驼队在此补给饮水、交换货物，再向布哈拉、赫拉特或波斯腹地进发，客栈税收滋养着整片绿洲。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.11")),
            ("caravan_power", ("0.05", "0.08", "0.12", "0.15")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_astrakhan_volga_port", "start": 464, "date": "1450.01.01", "cost": 500, "months": 120,
        "tex": "great_project_city_of_sarai.dds",
        "name": "阿斯特拉罕伏尔加商港",
        "desc": "阿斯特拉罕扼守伏尔加河入里海之处，莫斯科的毛皮、波斯的丝绸与希瓦的棉布在此换船转运。可汗的税吏与穆斯林、亚美尼亚、热那亚商人混居港市，使这座河港成为草原与农耕世界的交汇点。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.11")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.07")),
            ("caravan_power", ("0.05", "0.08", "0.12", "0.15")),
            ("global_sailors_modifier", ("0.05", "0.08", "0.12", "0.15")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_sofala_port", "start": 1186, "date": "1300.01.01", "cost": 500, "months": 120,
        "tex": "great_project_kilwa_city.dds",
        "name": "索法拉商港",
        "desc": "索法拉是莫诺莫塔帕高原黄金运往印度洋的出海口，斯瓦希里商人、阿拉伯帆船与内陆黄金商队在此相会。低矮的珊瑚石屋与清真寺沿着沙滩排开，港中帆樯常年满载黄金与象牙。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.11")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.07")),
            ("trade_steering", ("0.05", "0.08", "0.12", "0.15")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_ife_sacred_city", "start": 1146, "date": "1100.01.01", "cost": 500, "months": 120,
        "tex": "great_project_walls_benin2.dds",
        "name": "伊费圣城与奥杜杜瓦神庙",
        "desc": "伊费是约鲁巴人的圣城，传说奥杜杜瓦神从天上降下此处创世。城中神庙与王宫以铜与赤陶雕塑装点，伊费青铜头像的精湛工艺通过尼日尔河商路远播，使这座城市成为西非王权与神权的源头。",
        "country": [
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("religious_unity", ("0.05", "0.08", "0.12", "0.15")),
            ("culture_conversion_cost", ("-0.02", "-0.04", "-0.06", "-0.08")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_gao_askia_tomb", "start": 1133, "date": "1495.01.01", "cost": 500, "months": 120,
        "tex": "great_project_great_mosque_djenne.dds",
        "name": "加奥阿斯基亚陵",
        "desc": "桑海帝国阿斯基亚·穆罕默德一世在加奥营建陵墓，以泥砖砌成金字塔形高台，周围设清真寺与集会广场。朝圣归来的皇帝带回北非的建筑与学术，使加奥成为西非伊斯兰世界的政治与学术都会。",
        "country": [
            ("monthly_piety_accelerator", ("0.001", "0.0015", "0.002", "0.003")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("global_tax_modifier", ("0.02", "0.03", "0.04", "0.05")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25"))],
    },
    {
        "id": "eu4r_mombasa_jesus_fort", "start": 1202, "date": "1593.01.01", "cost": 500, "months": 120,
        "tex": "great_project_malta_forts.dds",
        "name": "蒙巴萨耶稣堡",
        "desc": "葡萄牙人于蒙巴萨岛南端修筑耶稣堡，以粗糙的珊瑚石墙与棱堡扼守印度洋季风航路，炮台俯瞰天然深水港。城堡既是殖民据点的象征，也是与阿曼、斯瓦希里诸城争夺东非海岸的枢纽。",
        "country": [
            ("naval_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("naval_forcelimit_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("trade_efficiency", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.5")),
            ("local_hostile_attrition", ("0.1", "0.2", "0.3", "0.5")),
        ],
    },
    {
        "id": "eu4r_hanoi_temple_literature", "start": 613, "date": "1070.01.01", "cost": 500, "months": 120,
        "tex": "great_project_temple_of_confucius.dds",
        "name": "升龙文庙国子监",
        "desc": "李朝圣宗于升龙城南建文庙，尊孔授经，后设国子监作为大越最高学府。庭院中的石龟驮着进士碑，记录历科科举及第者名姓，儒家礼乐与文官制度由此成为大越立国之基。",
        "country": [
            ("technology_cost", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("advisor_cost", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25"))],
    },
    {
        "id": "eu4r_sukhothai_wat", "start": 601, "date": "1292.01.01", "cost": 500, "months": 120,
        "tex": "great_project_bagan_temples.dds",
        "name": "素可泰大佛寺",
        "desc": "素可泰王朝的都城佛寺林立，寺中的石碑铭文记载了兰甘亨王创制泰文、弘扬上座部佛教的事迹。巨大的坐佛与莲瓣塔基无言叙述着泰人王国在湄南河流域的黄金时代。",
        "country": [
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("religious_unity", ("0.05", "0.08", "0.12", "0.15")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
        ],
        "province": [("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2"))],
    },
    {
        "id": "eu4r_suwon_hwaseong", "start": 4230, "date": "1796.01.01", "cost": 750, "months": 180,
        "tex": "great_project_himeji_castle.dds",
        "name": "水原华城",
        "desc": "朝鲜正祖为纪念父亲并拱卫首尔以南，命丁若镛督造水原华城。城垣融合东亚传统城制与起重滑车、砖石结构，设有瓮城、空心敌台与暗门，是朝鲜后期军事工程与君权中兴的象征。",
        "country": [
            ("garrison_size", ("0.05", "0.1", "0.15", "0.25")),
            ("land_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("stability_cost_modifier", ("-0.01", "-0.02", "-0.03", "-0.05")),
            ("governing_capacity_modifier", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.5")),
            ("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25")),
        ],
    },
    {
        "id": "eu4r_quanzhou_qingjing_mosque", "start": 1829, "date": "1009.01.01", "cost": 750, "months": 180,
        "tex": "great_project_porcelain_tower_nanjing.dds",
        "name": "泉州清净寺与刺桐港",
        "desc": "泉州（刺桐）在宋元时期是世界级大港，清净寺以花岗岩与青石砌成，阿拉伯商人、波斯药师与南海舶商在此聚居。刺桐港千帆竞发，瓷器、丝绸与香料由此销往印度洋与波斯湾。",
        "country": [
            ("trade_efficiency", ("0.03", "0.05", "0.08", "0.12")),
            ("global_trade_power", ("0.02", "0.03", "0.05", "0.08")),
            ("tolerance_heretic", ("0.5", "0.75", "1", "1.5")),
            ("global_sailors_modifier", ("0.05", "0.08", "0.12", "0.15")),
        ],
        "province": [
            ("province_trade_power_value", ("5", "10", "15", "25")),
            ("trade_value_modifier", ("0.05", "0.1", "0.15", "0.2")),
        ],
    },
    {
        "id": "eu4r_cuzco_coricancha", "start": 808, "date": "1438.01.01", "cost": 750, "months": 180,
        "tex": "great_project_machu_picchu.dds",
        "name": "库斯科太阳神殿与萨克塞瓦曼",
        "desc": "库斯科是印加帝国的「世界之脐」，太阳神殿以金箔与彩石装饰，巨大的多边形石墙承托起萨克塞瓦曼要塞。王室通过太阳崇拜与道路网点连起安第斯山脉，使库斯科成为帝国的心脏。",
        "country": [
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("stability_cost_modifier", ("-0.02", "-0.03", "-0.05", "-0.07")),
            ("legitimacy", ("0.5", "1", "1.5", "2")),
            ("development_cost", ("-0.02", "-0.03", "-0.05", "-0.07")),
        ],
        "province": [
            ("local_tax_modifier", ("0.05", "0.1", "0.15", "0.25")),
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.45")),
        ],
    },
    {
        "id": "eu4r_cholula_great_pyramid", "start": 2644, "date": "900.01.01", "cost": 500, "months": 120,
        "tex": "great_project_chichen_itza.dds",
        "name": "乔卢拉大金字塔",
        "desc": "乔卢拉的羽蛇神金字塔层层叠建数百斤石方，历经数代神庙叠加，成为中美洲体积最大的建筑之一。朝圣者与商旅云集于此，金字塔平台上的圣所既是祭祀中心，也是高原诸邦的条约见证地。",
        "country": [
            ("monthly_piety_accelerator", ("0.001", "0.0015", "0.002", "0.003")),
            ("tolerance_own", ("0.5", "0.75", "1", "1.5")),
            ("prestige", ("0.1", "0.2", "0.3", "0.5")),
            ("religious_unity", ("0.05", "0.08", "0.12", "0.15")),
        ],
        "province": [
            ("local_tax_modifier", ("0.05", "0.1", "0.15", "0.2")),
            ("local_unrest", ("-1", "-1", "-2", "-2")),
        ],
    },
    {
        "id": "eu4r_havana_morro", "start": 484, "date": "1589.01.01", "cost": 750, "months": 180,
        "tex": "great_project_fuerte_del_morro.dds",
        "name": "哈瓦那莫罗要塞",
        "desc": "哈瓦那莫罗要塞雄踞海湾入口的岩崖，石砌炮台与灯塔眺望佛罗里达海峡。西班牙人以此守护运宝船队免受海盗与私掠舰的袭扰，堡垒与护城石墙使哈瓦那成为「西印度群岛的钥匙」。",
        "country": [
            ("naval_morale", ("0.02", "0.03", "0.05", "0.07")),
            ("naval_forcelimit_modifier", ("0.05", "0.08", "0.12", "0.15")),
            ("trade_efficiency", ("0.02", "0.03", "0.05", "0.07")),
        ],
        "province": [
            ("local_defensiveness", ("0.1", "0.2", "0.3", "0.5")),
            ("local_hostile_attrition", ("0.1", "0.2", "0.3", "0.5")),
        ],
    },
]


def main() -> int:
    ids = [d["id"] for d in DATA]
    if len(ids) != 28 or len(set(ids)) != 28:
        raise SystemExit(f"expected exactly 28 unique new monuments, got {len(ids)}")
    starts = [d["start"] for d in DATA]
    if len(set(starts)) != 28:
        raise SystemExit("duplicate start province among new monuments")
    overlap = set(starts) & VANILLA_USED
    if overlap:
        raise SystemExit(f"new monuments conflict with vanilla start provinces: {sorted(overlap)}")
    missing_provs = [s for s in starts if not (GAME_DIR / "history" / "provinces").glob(f"{s} - *.txt")]
    prov_names = lib.parse_province_names()
    missing_ids = [s for s in starts if s not in prov_names]
    if missing_ids:
        raise SystemExit(f"province IDs do not exist in history/provinces: {missing_ids}")
    missing_tex = [d["tex"] for d in DATA if not (TEX_DIR / d["tex"]).is_file()]
    if missing_tex:
        raise SystemExit(f"texture files missing in game dir: {missing_tex}")

    mon_blocks = []
    gfx_entries = []
    loc_lines = ["l_english:", ""]

    for d in DATA:
        mid = d["id"]
        lines = [f"{mid} = {{", "\t# province it starts in", f"\tstart = {d['start']}", "",
                 "\t# date built in real life (so anything built during game time will be there if you start a game after that date)",
                 f"\tdate = {d['date']}", "", "\t#time to build", "\ttime = {", f"\t\tmonths = {d['months']}", "\t}", "",
                 "\t#how much to build one", f"\tbuild_cost = {d['cost']}", "", "\t#can we move it?", "\tcan_be_moved = no", "",
                 "\t#time to move the project one unit of distance, in days", "\tmove_days_per_unit_distance = 1", "",
                 "\t#tier that the project starts at when first placed in the game", "\tstarting_tier = 0", "", "\t#project type",
                 "\ttype = monument", "", "\t#can we build it?", "\tbuild_trigger = {", "\t}", "", "\t#what to do when it's built",
                 "\ton_built = {", "\t}", "", "\t#what to do when it's destroyed", "\ton_destroyed = {", "\t}", "",
                 "\t#can our country use it?", "\tcan_use_modifiers_trigger = {", "\t}", "", "\t#can our country upgrade it?",
                 "\tcan_upgrade_trigger = {", "\t}", "", "\t#can our country keep it or is it destroyed when we get hold of it?",
                 "\tkeep_trigger = {", "\t}", "", "\t#tier data"]
        for tier_idx, tier_name in enumerate(["tier_0", "tier_1", "tier_2", "tier_3"]):
            upgrade_months = [0, 120, 240, 480][tier_idx]
            upgrade_cost = [0, 1000, 2500, 5000][tier_idx]
            lines += [
                f"\t{tier_name} = {{",
                "\t\t#time to upgrade to this level",
                "\t\tupgrade_time = {",
                f"\t\t\tmonths = {upgrade_months}",
                "\t\t}",
                "",
                "\t\t#cost to upgrade to this level",
                "\t\tcost_to_upgrade = {",
                f"\t\t\tfactor = {upgrade_cost}",
                "\t\t}",
                "",
                "\t\t#what modifiers are added to the province when we have this project here on this tier",
                "\t\tprovince_modifiers = {",
            ]
            for key, vals in d.get("province", []):
                lines.append(f"\t\t\t{key} = {vals[tier_idx]}")
            lines += [
                "\t\t}",
                "",
                "\t\t#what modifiers are added to the provinces in the map area when we have this project here on this tier",
                "\t\tarea_modifier = {",
                "\t\t}",
                "",
                "\t\t#what modifiers are added to the country when we have this project here on this tier",
                "\t\tcountry_modifiers = {",
            ]
            for key, vals in d.get("country", []):
                lines.append(f"\t\t\t{key} = {vals[tier_idx]}")
            lines += [
                "\t\t}",
                "",
                "\t\t#what effects happen when this tier is achieved",
                "\t\ton_upgraded = {",
                "\t\t}",
                "\t}",
            ]
        lines += ["}", ""]
        mon_blocks.append("\n".join(lines))

        tex_path = f"gfx//interface//great_projects//{d['tex']}"
        gfx_entries.append(
            "\tspriteType = {\n"
            f"\t\tname = \"GFX_great_project_{mid}\"\n"
            f"\t\ttexturefile = \"{tex_path}\"\n"
            "\t}"
        )

        loc_lines.append(f" {mid}:0 \"{d['name']}\"")
        loc_lines.append(f" {mid}_desc:0 \"{d['desc']}\"")
        loc_lines.append("")

    TARGET_MON.parent.mkdir(parents=True, exist_ok=True)
    TARGET_MON.write_text("\n".join(mon_blocks) + "\n", encoding="utf-8", newline="\n")

    gfx_text = "spriteTypes = {\n" + "\n\n".join(gfx_entries) + "\n}\n"
    TARGET_GFX.parent.mkdir(parents=True, exist_ok=True)
    TARGET_GFX.write_text(gfx_text, encoding="utf-8", newline="\n")

    TARGET_LOC.parent.mkdir(parents=True, exist_ok=True)
    TARGET_LOC.write_text("\n".join(loc_lines).rstrip() + "\n", encoding="utf-8", newline="\n")

    print(f"Wrote {TARGET_MON} ({len(mon_blocks)} monuments)")
    print(f"Wrote {TARGET_GFX} ({len(gfx_entries)} spriteTypes)")
    print(f"Wrote {TARGET_LOC} ({len(DATA)*2} keys)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

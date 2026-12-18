"""Generate the 40-event Republic/Parliament flavour expansion.

Outputs:
  * source/events/eu4r_election_flavor.txt     (15 events, namespace eu4r_elec)
  * source/events/eu4r_parliament_flavor.txt   (15 events, namespace eu4r_parl_ev)
  * source/events/eu4r_republic_flavor.txt     (10 events, namespace eu4r_rep_ev)
  * source/common/event_modifiers/eu4r_parliament_flavor_modifiers.txt
  * source/localisation/eu4r_republic_flavor_l_english.yml

Every event has exactly 3 options with ai_chance, a 30-year independent cooldown
flag, valid vanilla event pictures, 80-180 CJK character descriptions, and no
add_years_of_income.

Run: python tools/gen_republic_parliament_flavor.py
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


KEEP_KEYWORDS = [
    "稳定", "秩序", "治安", "民变", "叛乱", "动乱", "民怨", "民心", "安抚", "赈",
    "灾", "荒", "疫", "饥", "太平", "和平", "安定", "团结", "守法", "民生",
    "社会", "起义", "抗议", "罢工", "民情", "乡民", "百姓", "水利", "治理",
    "饥荒", "流民", "匪",
]

REWARDS = [
    ("add_prestige", "5"),
    ("add_adm_power", "25"),
    ("add_dip_power", "25"),
    ("add_mil_power", "25"),
    ("add_treasury", "25"),
    ("add_manpower", "2"),
    ("add_army_tradition", "2"),
    ("add_navy_tradition", "2"),
]


def effect_key(effect: str) -> str:
    return effect.split("=", 1)[0].strip()


def choose_reward(existing_keys: set[str], seed: str) -> str:
    available = [r for r in REWARDS if r[0] not in existing_keys] or REWARDS
    digest = hashlib.md5(seed.encode("ascii")).hexdigest()
    key, value = available[int(digest, 16) % len(available)]
    return f"{key} = {value}"


def govern_stability(events: list[dict], ns: str) -> None:
    """Keep at most one thematic +1 stability option; replace the rest."""
    for ev in events:
        text = " ".join([ev["title"], ev["desc"], *[o["name"] for o in ev["options"]]])
        keep_event = any(k in text for k in KEEP_KEYWORDS)
        keep_idx = -1
        if keep_event:
            for i, opt in enumerate(ev["options"]):
                if any(re.match(r"add_stability\s*=\s*[1-9]", e) for e in opt["effects"]):
                    keep_idx = i
                    break
        for i, opt in enumerate(ev["options"]):
            existing_keys = {effect_key(e) for e in opt["effects"]}
            new_effects: list[str] = []
            occurrence = 0
            kept_one = False
            for effect in opt["effects"]:
                m = re.match(r"add_stability\s*=\s*([0-9.]+)\s*$", effect)
                if m and float(m.group(1)) > 0:
                    if i == keep_idx and not kept_one:
                        new_effects.append("add_stability = 1")
                        kept_one = True
                    else:
                        reward = choose_reward(existing_keys, f"{ns}.{ev['num']}:{i}:{occurrence}")
                        new_effects.append(reward)
                        existing_keys.add(effect_key(reward))
                        occurrence += 1
                else:
                    new_effects.append(effect)
            opt["effects"] = new_effects
            if i == keep_idx and kept_one:
                opt["trigger"] = ["NOT = { stability = 3 }"]


MODIFIERS: list[tuple[str, str, str, dict[str, float]]] = [
    # 选举与竞选
    ("eu4r_ev_elec_clean_race", "清廉竞选", "共和选举风气清明：稳定度成本 -5%，每年共和传统 +0.10。",
     {"stability_cost_modifier": -0.05, "republican_tradition": 0.10}),
    ("eu4r_ev_elec_open_debate", "公开政见辩论", "候选人公开辩论政见：每年威望 +0.5，理念成本 -3%。",
     {"prestige": 0.5, "idea_cost": -0.03}),
    ("eu4r_ev_elec_redistrict", "选区重划", "选区按人口与税基重新划分：全国税收 +3%，全国不安 +0.5。",
     {"global_tax_modifier": 0.03, "global_unrest": 0.5}),
    ("eu4r_ev_elec_general_fame", "军功将领声望", "军功将领参政带来威望与军心：陆军传统 +0.5，陆军士气 +2%。",
     {"army_tradition": 0.5, "land_morale": 0.02}),
    ("eu4r_ev_elec_merchant_funds", "商帮献金风波", "商帮献金换取政策影响：贸易效率 +3%，每年腐败 +0.03。",
     {"trade_efficiency": 0.03, "yearly_corruption": 0.03}),
    ("eu4r_ev_elec_wider_suffrage", "扩大选举权", "更多公民获得投票权：全国不安 -1，每年共和传统 +0.20。",
     {"global_unrest": -1.0, "republican_tradition": 0.20}),
    ("eu4r_ev_elec_count_audit", "计票清查", "公开清查计票程序：每年腐败 -0.02，每年共和传统 +0.10。",
     {"yearly_corruption": -0.02, "republican_tradition": 0.10}),
    ("eu4r_ev_elec_term_debate", "任期限制辩论", "围绕任期限制的公开辩论：改革推进 +5%，稳定度成本 +5%。",
     {"reform_progress_growth": 0.05, "stability_cost_modifier": 0.05}),
    ("eu4r_ev_elec_street_rally", "街头竞选集会", "街头集会点燃选民热情：每年威望 +0.5，全国不安 +0.5。",
     {"prestige": 0.5, "global_unrest": 0.5}),
    ("eu4r_ev_elec_unity_slate", "联合推举", "跨派系联合推举稳定政局：稳定度成本 -5%，每年共和传统 +0.10。",
     {"stability_cost_modifier": -0.05, "republican_tradition": 0.10}),
    # 议会制
    ("eu4r_ev_parl_budget_oversight", "预算质询", "议会年度预算质询见效：每年腐败 -0.02，全国税收 +3%。",
     {"yearly_corruption": -0.02, "global_tax_modifier": 0.03}),
    ("eu4r_ev_parl_filibuster", "冗长辩论", "反对派以冗长辩论拖延议事：稳定度成本 +5%，改革推进 -5%。",
     {"stability_cost_modifier": 0.05, "reform_progress_growth": -0.05}),
    ("eu4r_ev_parl_public_works", "选区工程", "议会拨款兴修选区工程：建造花费 -5%，发展成本 -3%。",
     {"build_cost": -0.05, "development_cost": -0.03}),
    ("eu4r_ev_parl_impeachment", "弹劾问责", "议会弹劾贪腐大臣：每年腐败 -0.03，每年威望 +0.5。",
     {"yearly_corruption": -0.03, "prestige": 0.5}),
    ("eu4r_ev_parl_trade_hearing", "贸易听证", "议会听证会审查贸易公司：贸易效率 +3%，全球贸易力量 +3%。",
     {"trade_efficiency": 0.03, "global_trade_power": 0.03}),
    ("eu4r_ev_parl_gazette", "议会公报", "议会辩论公报公开发行：每年威望 +0.5，理念成本 -3%。",
     {"prestige": 0.5, "idea_cost": -0.03}),
    ("eu4r_ev_parl_war_audit", "军费审计", "议会审计战时军费：战争疲劳 -0.05，全国不安 -0.5。",
     {"war_exhaustion": -0.05, "global_unrest": -0.5}),
    ("eu4r_ev_parl_gridlock", "立法僵局", "议会派系对立形成立法僵局：稳定度成本 +8%，改革推进 -8%。",
     {"stability_cost_modifier": 0.08, "reform_progress_growth": -0.08}),
    ("eu4r_ev_parl_petition", "万民请愿", "万民请愿书迫使议会回应民意：全国不安 -0.5，每年威望 +0.25。",
     {"global_unrest": -0.5, "prestige": 0.25}),
    ("eu4r_ev_parl_compromise", "议会折中", "议会各派达成折中：稳定度成本 -5%，行政效率 +2%。",
     {"stability_cost_modifier": -0.05, "administrative_efficiency": 0.02}),
    ("eu4r_ev_parl_university", "议会兴学", "议会专项拨款兴办大学：理念成本 -3%，科技成本 -3%，每年威望 +0.25。",
     {"idea_cost": -0.03, "technology_cost": -0.03, "prestige": 0.25}),
    # 共和制日常治理
    ("eu4r_ev_rep_civic_charter", "市政自治宪章", "授予自由市更清晰的自治宪章：全国税收 +3%，自治度 -2%。",
     {"global_tax_modifier": 0.03, "global_autonomy": -0.02}),
    ("eu4r_ev_rep_militia_review", "公民民兵检阅", "年度民兵检阅振奋城邦军心：人力恢复 +5%，陆军士气 +2%。",
     {"manpower_recovery_speed": 0.05, "land_morale": 0.02}),
    ("eu4r_ev_rep_public_monument", "共和纪念碑", "共和广场与公共纪念碑落成：每年威望 +0.5，稳定度成本 -3%。",
     {"prestige": 0.5, "stability_cost_modifier": -0.03}),
    ("eu4r_ev_rep_senior_statesman", "元老致仕", "资深元老致仕后仍入顾问席：顾问花费 -5%，改革推进 +5%。",
     {"advisor_cost": -0.05, "reform_progress_growth": 0.05}),
    ("eu4r_ev_rep_public_bond", "共和公债", "银行家承销共和公债：利息 -1，生产效率 +2%。",
     {"interest": -1, "production_efficiency": 0.02}),
    ("eu4r_ev_rep_free_port", "自由港特许", "设立自由港免税特区：贸易效率 +5%，全球贸易力量 +5%。",
     {"trade_efficiency": 0.05, "global_trade_power": 0.05}),
    ("eu4r_ev_rep_satire", "讽刺版画风行", "政治讽刺版画风行市井：每年威望 +0.25，创新获得 +5%。",
     {"prestige": 0.25, "innovativeness_gain": 0.05}),
    ("eu4r_ev_rep_jury_reform", "陪审独立判例", "陪审团独立裁判形成判例：每年腐败 -0.02，稳定度成本 -3%。",
     {"yearly_corruption": -0.02, "stability_cost_modifier": -0.03}),
    ("eu4r_ev_rep_transparency", "执政官财产公开", "执政官与高官财产公开：每年腐败 -0.03，每年共和传统 +0.10。",
     {"yearly_corruption": -0.03, "republican_tradition": 0.10}),
    ("eu4r_ev_rep_colonial_voice", "海外领地代表权", "海外领地与新省获得议会代表权：治理容量 +5%，全国不安 -0.5。",
     {"governing_capacity_modifier": 0.05, "global_unrest": -0.5}),
]


def O(name: str, ai: int, effects: list[str], mod: tuple[str, int] | None = None) -> dict:
    return {"name": name, "ai": ai, "effects": effects, "mod": mod}


ELECTION_EVENTS = [
    {
        "num": 1, "title": "竞选贿选丑闻", "picture": "CORRUPTION_eventPicture",
        "desc": "大选临近，候选人以现金与官职许诺换取选票的丑闻被揭发，市集与酒馆里议论纷纷。支持者辩称这不过是旧例，反对者则要求立即查办。共和国的选举信誉正悬于一线，执政官必须决定如何收场。",
        "options": [
            O("彻查贿选并公开名单", 40, ["add_republican_tradition = 2", "add_corruption = -0.3", "add_stability = -1"], ("eu4r_ev_elec_clean_race", 1460)),
            O("只惩办小吏以保全大局", 35, ["add_stability = 1", "add_corruption = 0.15", "add_republican_tradition = -1"]),
            O("借势立法收紧竞选资金", 25, ["add_adm_power = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_clean_race", 2555)),
        ],
    },
    {
        "num": 2, "title": "报刊公开政见辩论", "picture": "DEBATE_REPUBLICAN_eventPicture",
        "desc": "共和国的报刊纷纷刊发候选人的政见长文，市民在广场上逐条辩驳，连偏远的市镇也传阅着油墨未干的报纸。开放辩论既能澄清政纲，也可能激化派系对立；若加以限制，又会招致钳制舆论的指责。",
        "options": [
            O("资助各报公开辩论政见", 45, ["add_treasury = -25", "add_prestige = 5"], ("eu4r_ev_elec_open_debate", 1460)),
            O("限制报纸刊载激烈言论", 25, ["add_stability = 1", "add_republican_tradition = -1"]),
            O("由官方公报汇总各方主张", 30, ["add_adm_power = -10", "add_republican_tradition = 1"], ("eu4r_ev_elec_open_debate", 1825)),
        ],
    },
    {
        "num": 3, "title": "选区重划争议", "picture": "CITY_VIEW_eventPicture",
        "desc": "旧选区边界已与人口分布严重脱节，执政党被指借重划选区巩固席位，反对派则讥讽新地图形同蝾螈。若按党派利益划分，短期或可多得议席；若设独立委员会，又须触动盘根错节的地方势力。选区地图一经公布，各地报纸便争相刊载讽刺漫画。",
        "options": [
            O("按执政党方案重划选区", 35, ["add_adm_power = -15", "add_republican_tradition = -2"], ("eu4r_ev_elec_redistrict", 2555)),
            O("设立独立委员会主持重划", 35, ["add_adm_power = -25", "add_corruption = -0.2", "add_republican_tradition = 2"], ("eu4r_ev_elec_clean_race", 1460)),
            O("维持旧边界暂不更动", 30, ["add_stability = 1", "add_republican_tradition = -1"]),
        ],
    },
    {
        "num": 4, "title": "军功将领参选风波", "picture": "LAND_MILITARY_eventPicture",
        "desc": "一位在边境战役中声名大噪的将领宣布参选执政官，老兵与市民夹道欢呼，元老院却担忧军人干政会侵蚀共和传统。若准其参选，或能借军功凝聚人心；若禁军人参政，又恐寒了边军将士之心。全城都在等待元老院的最终答复。",
        "options": [
            O("准许将领依法参选", 40, ["add_army_tradition = 5", "add_republican_tradition = -1"], ("eu4r_ev_elec_general_fame", 1825)),
            O("禁止现役军人竞选执政官", 35, ["add_republican_tradition = 2", "add_army_tradition = -5"]),
            O("劝其退役后再行参选", 25, ["add_prestige = -5", "add_stability = 1"], ("eu4r_ev_elec_general_fame", 1460)),
        ],
    },
    {
        "num": 5, "title": "商帮政治献金案", "picture": "MERCHANTS_TALKING_eventPicture",
        "desc": "几家经营海外贸易的商帮向多名候选人输送巨额献金，账册在码头仓库被意外搜出。商帮声称这是资助共和的义举，市民却质疑议席已被金钱收买。接受献金可解国库燃眉之急，拒之则须另寻财源。",
        "options": [
            O("接受献金并许诺政策倾斜", 35, ["add_treasury = 60", "add_corruption = 0.3"], ("eu4r_ev_elec_merchant_funds", 1460)),
            O("退还献金并立法公开账目", 40, ["add_treasury = -25", "add_corruption = -0.2", "add_republican_tradition = 1"], ("eu4r_ev_elec_clean_race", 2555)),
            O("公开涉案捐资者名单", 25, ["add_republican_tradition = 2", "add_stability = -1"]),
        ],
    },
    {
        "num": 6, "title": "选民资格扩权呼声", "picture": "STREET_SPEECH_eventPicture",
        "desc": "工匠、水手与佃农聚集在市政厅前，要求废除财产资格限制、让更多纳税公民获得选票。扩大选举权可巩固共和根基，却可能动摇原有选区的利益格局；维持旧制虽稳，却与社会潮流渐行渐远。市政厅外的请愿队伍直到深夜仍未散去。",
        "options": [
            O("立即扩大公民选举权", 35, ["add_republican_tradition = 3", "add_stability = -1"], ("eu4r_ev_elec_wider_suffrage", 2555)),
            O("维持现有财产资格限制", 30, ["add_stability = 1", "add_republican_tradition = -2"]),
            O("分阶段放宽选民财产门槛", 35, ["add_adm_power = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_wider_suffrage", 1825)),
        ],
    },
    {
        "num": 7, "title": "计票舞弊清查", "picture": "ACCUSATION_eventPicture",
        "desc": "计票所传出选票箱被调换、票数平白多出数百张的传言，落选者已扬言上告。重新清点需要时间与公信力，也可能揭开更多不堪的内幕；若草草结案，虽能保住体面，却会让舞弊者更加有恃无恐。监察官已带人封存了城中最关键的几处票箱。",
        "options": [
            O("封存票箱并逐区重新计票", 40, ["add_treasury = -20", "add_republican_tradition = 2", "add_stability = -1"], ("eu4r_ev_elec_count_audit", 2555)),
            O("宣布结果有效以尽快结案", 30, ["add_stability = 1", "add_corruption = 0.2", "add_republican_tradition = -2"]),
            O("改革计票制度并引入监票员", 30, ["add_adm_power = -25", "add_corruption = -0.3"], ("eu4r_ev_elec_count_audit", 1460)),
        ],
    },
    {
        "num": 8, "title": "连任任期限制辩论", "picture": "ELECTION_REPUBLICAN_eventPicture",
        "desc": "执政官任期将满，支持者主张延长其连任届数，以延续既定国策；反对者援引共和先例，警告长期在位会滋生个人专断。围绕任期限制的辩论从元老院蔓延到街头，任何决定都将写入共和宪政的记忆。",
        "options": [
            O("严格执行既有任期限制", 40, ["add_republican_tradition = 3", "add_stability = -1"], ("eu4r_ev_elec_term_debate", 1460)),
            O("修宪放宽执政官连任限制", 25, ["add_stability = 1", "add_republican_tradition = -3"]),
            O("交由公民投票决定任期规则", 35, ["add_adm_power = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_term_debate", 1825)),
        ],
    },
    {
        "num": 9, "title": "街头竞选演说骚动", "picture": "STREET_SPEECH_eventPicture",
        "desc": "竞选者在广场搭起木台发表演说，支持者与反对者由喝骂推搡演变成街头骚动，巡夜民兵一时难以控制局面。禁止集会可以迅速恢复秩序，却会坐实压制民意的指责；放开集会则可能让冲突继续蔓延。",
        "options": [
            O("准许街头演说并加派警力", 40, ["add_prestige = 5", "add_stability = -1"], ("eu4r_ev_elec_street_rally", 1460)),
            O("禁止街头集会以恢复秩序", 30, ["add_stability = 1", "add_republican_tradition = -2"]),
            O("改在市政厅与公共礼堂办会", 30, ["add_treasury = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_open_debate", 1460)),
        ],
    },
    {
        "num": 10, "title": "卸任执政官体面退隐", "picture": "COURT_eventPicture",
        "desc": "任期届满的执政官即将交卸印信，按照共和旧例应归还广场并保留体面待遇。有人主张大加尊崇以酬其劳，有人要求清查其在任账目，也有人主张一切从简，以免开创个人崇拜的先例。元老院为此专门召开了一场礼仪与清算之争的会议。",
        "options": [
            O("厚赐荣典送其体面退隐", 40, ["add_treasury = -25", "add_stability = 1", "add_prestige = 5"], ("eu4r_ev_elec_clean_race", 1460)),
            O("依例交卸不另设荣典", 35, ["add_republican_tradition = 1"]),
            O("离任前坚持清查任内账目", 25, ["add_corruption = -0.3", "add_republican_tradition = -1"], ("eu4r_ev_elec_count_audit", 1460)),
        ],
    },
    {
        "num": 11, "title": "跨派系联合推举", "picture": "DIPLOMACY_SIGNING_eventPicture",
        "desc": "面对物价飞涨与边境紧张，原本互相攻讦的几个派系开始密谈联合推举一位折中人选。联合政府有望平息党争，却也可能因分赃不均而沦为利益交易；若拒绝联合，单一派系上台又将面对持续的抵制。",
        "options": [
            O("促成跨派系联合推举", 40, ["add_stability = 1", "add_republican_tradition = 2"], ("eu4r_ev_elec_unity_slate", 2555)),
            O("拒绝交易坚持本党独自参选", 30, ["add_republican_tradition = 1", "add_stability = -1"]),
            O("先谈判共同施政纲领再联合", 30, ["add_adm_power = -25"], ("eu4r_ev_elec_unity_slate", 1825)),
        ],
    },
    {
        "num": 12, "title": "外邦密使暗中干预选举", "picture": "SPY_eventPicture",
        "desc": "安全官员截获一封密信，显示某邻国使节正以黄金与密约资助亲外候选人，试图左右共和国的下一届执政官。公开此事可激起国民义愤，却也可能被指责为执政党抹黑对手；秘密处理则难以澄清传闻。",
        "options": [
            O("驱逐密使并公开其阴谋", 40, ["add_prestige = 5", "add_dip_power = -25", "add_republican_tradition = 2"], ("eu4r_ev_elec_clean_race", 1460)),
            O("收下外邦资金以充竞选之用", 25, ["add_treasury = 75", "add_corruption = 0.3", "add_republican_tradition = -2"]),
            O("静观其变并加强选举监察", 35, ["add_dip_power = -20", "add_republican_tradition = 1"], ("eu4r_ev_elec_count_audit", 1460)),
        ],
    },
    {
        "num": 13, "title": "战时紧急延选争议", "picture": "WAR_OF_THE_ROSES_eventPicture", "extra_trigger": ["is_at_war = yes"],
        "desc": "战火未熄，原定的大选是否如期举行成了争论焦点。内阁希望延后选举以稳定战时指挥，反对派则警告这是走向独裁的第一步。若坚持按期投票，前线将士与后方选民都将承受动荡；若延期，又须为共和程序留下交代。",
        "options": [
            O("以战时为由推迟本轮选举", 30, ["add_stability = 1", "add_mil_power = 25", "add_republican_tradition = -2"]),
            O("顶住战火坚持按期投票", 45, ["add_republican_tradition = 3", "add_stability = -1"], ("eu4r_ev_elec_unity_slate", 1460)),
            O("缩短竞选期并设战时投票点", 25, ["add_treasury = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_count_audit", 1460)),
        ],
    },
    {
        "num": 14, "title": "新任执政官施政纲领质询", "picture": "LIBERUM_VETO_eventPicture",
        "desc": "新当选的执政官按例向元老院与公民代表陈述施政纲领，议员们围绕税制、军备与外交路线提出一连串质询。若逐条给出详细承诺，难免受制于日后兑现；若含糊其辞，又会被讥为没有担当。市民与议员都紧盯着执政官的一言一行。",
        "options": [
            O("公布详尽的施政纲领与账册", 40, ["add_adm_power = -25", "add_prestige = 5"], ("eu4r_ev_elec_open_debate", 1460)),
            O("只阐明智施政原则不设细目", 25, ["add_stability = 1"]),
            O("接受议会质询并逐项答辩", 35, ["add_republican_tradition = 2", "add_dip_power = -15"], ("eu4r_ev_elec_open_debate", 1825)),
        ],
    },
    {
        "num": 15, "title": "地方选区抵制投票", "picture": "ANGRY_MOB_eventPicture",
        "desc": "数个边远选区以道路失修、税负不公为由宣布抵制本轮投票，地方头面人物在教堂门口张贴抗议告示。若一味妥协，恐各地争相要挟；若派员强压，又可能把地方不满推向公开叛乱。地方代表声称若得不到答复，将联合抵制下一轮征税。",
        "options": [
            O("与地方代表谈判并追加拨款", 40, ["add_treasury = -30", "add_stability = 1"], ("eu4r_ev_elec_unity_slate", 1460)),
            O("派遣专员监督各选区投票", 35, ["add_adm_power = -25", "add_republican_tradition = 1"], ("eu4r_ev_elec_count_audit", 1460)),
            O("不承认抵制并照常开票", 25, ["add_stability = -1", "add_republican_tradition = -1"]),
        ],
    },
]

PARLIAMENT_EVENTS = [
    {
        "num": 1, "title": "议会质询年度预算", "picture": "ECONOMY_eventPicture",
        "desc": "财政大臣将年度预算案摆上议席，议员们逐项追问税入去向与军费开支，质疑声此起彼伏。若支持财政整顿，地方工程势必延后；若增加地方拨款，又须另辟财源。预算案悬而未决，市面已开始揣测。议员们要求财政大臣当场作出解释。",
        "options": [
            O("支持财政整顿与节约开支", 40, ["add_corruption = -0.2", "add_stability = 1"], ("eu4r_ev_parl_budget_oversight", 1825)),
            O("增加地方拨款以换取支持", 35, ["add_treasury = -40", "add_stability = 1"], ("eu4r_ev_parl_public_works", 1460)),
            O("搁置预算案继续审议", 25, ["add_stability = -1"], ("eu4r_ev_parl_gridlock", 1460)),
        ],
    },
    {
        "num": 2, "title": "反对派议员拉布阻挠议事", "picture": "SEJM_eventPicture",
        "desc": "反对派议员轮番登台，以冗长演说拖延一项关键法案的表决，议事钟从清晨敲到深夜。若限制发言时长，多数派可强行推进，却会落得压制少数派之名；若由着他们讲下去，法案可能拖到会期结束。议事厅内气氛紧张，旁听席挤满了市民。",
        "options": [
            O("限制单人发言时长并交付表决", 40, ["add_adm_power = -25", "add_stability = 1"], ("eu4r_ev_parl_compromise", 1460)),
            O("让反对派把话讲完再行表决", 30, ["add_prestige = 5", "add_stability = -1"], ("eu4r_ev_parl_filibuster", 1460)),
            O("以多数优势强行中止辩论", 30, ["add_stability = -1"], ("eu4r_ev_parl_filibuster", 1825)),
        ],
    },
    {
        "num": 3, "title": "地方选区联名请愿修港筑路", "picture": "CITY_DEVELOPMENT_eventPicture",
        "desc": "沿海数个选区联名递交请愿书，请求议会拨款整修港口与驿道，称此举可振兴商贸、充实税源。财政部却提醒国库并不宽裕，若开了先例，其他选区必将接踵而来。请愿代表已在大厅外静候答复。他们表示若再拖延，将联合抵制下次选举。",
        "options": [
            O("全额拨款兴修港口与道路", 40, ["add_treasury = -50"], ("eu4r_ev_parl_public_works", 2555)),
            O("由地方自筹一半经费", 35, ["add_treasury = -20", "add_stability = 1"], ("eu4r_ev_parl_public_works", 1460)),
            O("以国库紧张为由驳回请愿", 25, ["add_stability = -1"]),
        ],
    },
    {
        "num": 4, "title": "议会弹劾贪腐大臣", "picture": "ACCUSATION_eventPicture",
        "desc": "一份账册显示某位手握实权的大臣长期收受承包商贿赂，反对派议员随即提出弹劾动议。执政内阁担心弹劾会牵出更多同僚，主张令其体面辞职；若议会执意追究，朝野对峙势必加剧。各大臣人人自危，宫廷与议会之间的气氛骤然紧张。",
        "options": [
            O("正式启动弹劾并公开审理", 40, ["add_corruption = -0.4", "add_stability = -1"], ("eu4r_ev_parl_impeachment", 1825)),
            O("令其辞职以保全体面", 40, ["add_corruption = -0.2", "add_prestige = 5"], ("eu4r_ev_parl_impeachment", 1460)),
            O("压下弹劾动议维持稳定", 20, ["add_stability = 1", "add_corruption = 0.2"], ("eu4r_ev_parl_gridlock", 1460)),
        ],
    },
    {
        "num": 5, "title": "特设听证会审查贸易公司", "picture": "MERCHANTS_TALKING_eventPicture",
        "desc": "议会特设听证会传唤数家特许贸易公司的管事，追问其垄断航线、压低收购价与私吞关税的传闻。公开听证可回应民意，却可能泄露商业机密；闭门审查便于细究账目，却难平息外界猜疑。听证会尚未开始，旁听席上已挤满商人与市民。",
        "options": [
            O("公开听证并传唤全部管事", 40, ["add_corruption = -0.2"], ("eu4r_ev_parl_trade_hearing", 1825)),
            O("闭门审查并只公布结论", 35, ["add_corruption = -0.3", "add_prestige = -5"], ("eu4r_ev_parl_trade_hearing", 1460)),
            O("否决听证动议以免惊扰商界", 25, ["add_treasury = 40", "add_corruption = 0.2"], ("eu4r_ev_parl_gridlock", 1460)),
        ],
    },
    {
        "num": 6, "title": "议会辩论公报公开发行", "picture": "AULIC_COUNCIL_eventPicture",
        "desc": "有人提议将议会逐日辩论刊印成公报，向全国城镇发售，让选民得以知晓议员言行。支持者称这能开启民智、监督议员；反对者担心公开辩论会沦为党派攻讦的战场，甚至泄露不宜外传的议事内容。",
        "options": [
            O("拨款刊行议会辩论公报", 40, ["add_treasury = -25", "add_prestige = 5"], ("eu4r_ev_parl_gazette", 2555)),
            O("只刊印决议摘要与表决记录", 35, ["add_prestige = 2"], ("eu4r_ev_parl_gazette", 1460)),
            O("禁止辩论内容外传", 25, ["add_stability = 1", "add_prestige = -5"]),
        ],
    },
    {
        "num": 7, "title": "战时军费审计风波", "picture": "WAR_OF_THE_ROSES_eventPicture", "extra_trigger": ["is_at_war = yes"],
        "desc": "战事正酣，议会却发现军费账目中有大笔款项去向不明，怀疑有将领与军需官虚报兵额、侵吞粮饷。公开审计可整肃军纪，却可能在战时动摇前线；以军情为由保密，则等于默许弊端继续滋长。前线将领也派人回京打探风声，唯恐军心因此动摇。",
        "options": [
            O("公开审计并追缴虚报军费", 40, ["add_corruption = -0.3", "add_stability = -1"], ("eu4r_ev_parl_war_audit", 1825)),
            O("以军情为由秘密核查", 35, ["add_stability = 1", "add_corruption = 0.1"], ("eu4r_ev_parl_war_audit", 1460)),
            O("先追加军费保障前线再议", 25, ["add_treasury = -40", "add_mil_power = 25"]),
        ],
    },
    {
        "num": 8, "title": "两院立法僵局", "picture": "LIBERUM_VETO_eventPicture",
        "desc": "上院与下院围绕一项土地与税制法案互不相让，同一份文本在两端之间来回传递，会期已近尾声仍无结果。联席会议或可打破僵局，却会打破两院制衡；若交由仲裁，又等于把立法权让渡给第三方。",
        "options": [
            O("召开两院联席会议共同审议", 40, ["add_adm_power = -25", "add_stability = 1"], ("eu4r_ev_parl_compromise", 1825)),
            O("提交中立仲裁委员会裁断", 35, ["add_dip_power = -25", "add_stability = 1"], ("eu4r_ev_parl_compromise", 1460)),
            O("搁置法案待下届会期再审", 25, ["add_stability = -1"], ("eu4r_ev_parl_gridlock", 1825)),
        ],
    },
    {
        "num": 9, "title": "万民请愿书递交议厅", "picture": "STREET_SPEECH_eventPicture",
        "desc": "数万市民联名签署的请愿书被抬进议厅，要求减免战时附加税并追究失职官员。请愿者人潮久久不散，议员们既想回应民意，又担心开了街头施压的先例。议长宣布休会一刻，各派领袖紧急磋商。旁听席上的市民也分作两派，低声争论不休。",
        "options": [
            O("接受请愿并减免部分税项", 40, ["add_treasury = -30", "add_stability = 1"], ("eu4r_ev_parl_petition", 2555)),
            O("接收请愿书但不作承诺", 35, ["add_prestige = 2"], ("eu4r_ev_parl_petition", 1460)),
            O("驱散请愿人群并拒绝要求", 25, ["add_stability = -1"], ("eu4r_ev_parl_gridlock", 1460)),
        ],
    },
    {
        "num": 10, "title": "议员言论豁免权争议", "picture": "DEBATE_REPUBLICAN_eventPicture",
        "desc": "一名议员在辩论中公开指控内阁私下通敌，内阁要求剥夺其言论豁免并交付审判。反对派坚称议员在议厅内享有不受追究的发言权，若此例一开，今后谁还敢直言进谏？议会必须为自身权限划定边界。",
        "options": [
            O("确认议员在议厅内的言论豁免", 40, ["add_prestige = 5"], ("eu4r_ev_parl_compromise", 1825)),
            O("剥夺该议员豁免并交付审判", 30, ["add_stability = 1", "add_corruption = 0.1"], ("eu4r_ev_parl_gridlock", 1460)),
            O("交由专门法庭裁定权限边界", 30, ["add_adm_power = -25", "add_corruption = -0.2"], ("eu4r_ev_parl_compromise", 1460)),
        ],
    },
    {
        "num": 11, "title": "商业游说集团围堵议会", "picture": "BURGHER_ESTATE_eventPicture",
        "desc": "各大商行雇请的说客在议会回廊里昼夜穿梭，以宴席、礼物与竞选资金游说议员反对一项限制垄断的法案。议员们有人收下了好处，有人愤怒地公开了游说名单，民间对金钱政治的讥讽也日益尖锐。",
        "options": [
            O("立法限制游说并公开往来", 40, ["add_corruption = -0.3", "add_treasury = -20"], ("eu4r_ev_parl_budget_oversight", 1825)),
            O("接纳商行献金以充实府库", 30, ["add_treasury = 60", "add_corruption = 0.3"], ("eu4r_ev_parl_trade_hearing", 1460)),
            O("将全部游说记录刊入公报", 30, ["add_prestige = 5"], ("eu4r_ev_parl_gazette", 1460)),
        ],
    },
    {
        "num": 12, "title": "议长公正裁决风波", "picture": "COURT_eventPicture",
        "desc": "议长在一场激烈辩论中连续打断反对派发言，被指偏袒执政派系；支持者却认为议长有权维持秩序、制止无理取闹。若议会否决议长裁决，多数派权威受损；若支持议长，少数派恐将抵制议事。旁听席上的市民也分作两派，低声争论不休。",
        "options": [
            O("支持议长维持会场秩序的裁决", 40, ["add_stability = 1", "add_prestige = 2"], ("eu4r_ev_parl_compromise", 1460)),
            O("要求议长公开解释裁决理由", 35, ["add_prestige = 5"], ("eu4r_ev_parl_gazette", 1460)),
            O("投票罢免议长另选他人", 25, ["add_adm_power = -25", "add_stability = -1"], ("eu4r_ev_parl_gridlock", 1460)),
        ],
    },
    {
        "num": 13, "title": "地方抗税与无代表不纳税抗议", "picture": "ANGRY_MOB_eventPicture",
        "desc": "边境税关燃起篝火，抗议者高喊无代表不纳税，拒绝缴纳新设的通行税，并封锁了通往港口的道路。强硬弹压可迅速恢复征税，却可能酿成骚乱；取消税项或给予地方代表权，则能暂时平息众怒。地方议会则要求中央派员当面解释新税的去向。",
        "options": [
            O("取消争议税项以安抚地方", 40, ["add_treasury = -40", "add_stability = 1"], ("eu4r_ev_parl_petition", 1460)),
            O("派兵弹压并强行恢复征税", 25, ["add_stability = -2", "add_mil_power = -25", "add_treasury = 20"], ("eu4r_ev_parl_gridlock", 1460)),
            O("给予地方议会代表权并重新议税", 35, ["add_adm_power = -25"], ("eu4r_ev_parl_petition", 2555)),
        ],
    },
    {
        "num": 14, "title": "议会专项拨款兴办大学", "picture": "UNIVERSITY_eventPicture",
        "desc": "数位议员联名提议由议会专项拨款，在首府兴办一所讲授法学、医学与自然哲学的大学，为共和国培养文官与学者。财政部担忧开支不菲，教育派则强调这是共和长治久安的根本投资。各派议员都在盘算这笔钱能为自己选区带来什么。",
        "options": [
            O("全额拨款创办议会大学", 40, ["add_treasury = -50"], ("eu4r_ev_parl_university", 2555)),
            O("先拨一半经费试办", 35, ["add_treasury = -25"], ("eu4r_ev_parl_university", 1460)),
            O("由地方与行会自行筹办", 25, ["add_stability = -1"]),
        ],
    },
    {
        "num": 15, "title": "休会期行政越权争议", "picture": "DIPLOMACY_eventPicture",
        "desc": "议会休会期间，内阁以紧急事态为由颁布数道行政令，加征临时税并改组地方官署。议员们复会后发现既成事实，愤怒质问行政权是否已凌驾立法权之上。若追认，惯例或将延续；若追究，政局又要动荡。",
        "options": [
            O("追认行政令并要求事后备案", 40, ["add_stability = 1"], ("eu4r_ev_parl_compromise", 1460)),
            O("追究越权并弹劾相关大臣", 35, ["add_stability = -1", "add_corruption = -0.2"], ("eu4r_ev_parl_impeachment", 1825)),
            O("修订休会期授权法令", 25, ["add_adm_power = -25"], ("eu4r_ev_parl_budget_oversight", 1460)),
        ],
    },
]

REPUBLIC_EVENTS = [
    {
        "num": 1, "title": "市政厅自治宪章", "picture": "CITY_VIEW_eventPicture",
        "desc": "数座自由市联合请求共和国颁赐更明确的自治宪章，厘清市政厅与中央的税权、警权与司法权。给予宪章可安定市镇、激发自治活力，却也可能助长离心倾向；若维持中央督导，地方代表已流露出失望。",
        "options": [
            O("颁布市政自治宪章", 40, ["add_treasury = -30", "add_stability = 1"], ("eu4r_ev_rep_civic_charter", 2555)),
            O("维持旧制并加强中央督导", 30, ["add_stability = 1", "add_republican_tradition = -1"]),
            O("提交公民公投决定宪章", 30, ["add_adm_power = -25", "add_republican_tradition = 2"], ("eu4r_ev_rep_civic_charter", 1460)),
        ],
    },
    {
        "num": 2, "title": "公民民兵年度检阅", "picture": "CITY_DEVELOPMENT_eventPicture",
        "desc": "共和国广场上，各街区公民民兵列队接受年度检阅，旗帜与火枪在阳光下熠熠生辉。扩编民兵可展示共和防卫的决心，却会增加军费与训练负担；若精简队伍，又会被指削弱城邦自卫之力。检阅结束后，各街区还举行了简朴的公民宣誓。",
        "options": [
            O("扩编民兵并举行盛大检阅", 40, ["add_mil_power = -25"], ("eu4r_ev_rep_militia_review", 2555)),
            O("精简民兵并把经费用作他途", 30, ["add_treasury = 20", "add_army_tradition = 5"]),
            O("维持现有规模按例检阅", 30, ["add_stability = 1", "add_republican_tradition = 1"]),
        ],
    },
    {
        "num": 3, "title": "共和广场与公共纪念碑", "picture": "IMPORTANT_STATUE_eventPicture",
        "desc": "雕塑家呈上公共纪念碑的图样，计划在共和广场中央树立先贤与公民卫士的群像。兴建纪念碑可凝聚共和认同，却要耗费巨资；若停建改以经费赈济贫民，虽得民心，却少了象征共和气度的地标。元老院为此争论良久，仍未就碑文措辞达成一致。",
        "options": [
            O("拨款兴建宏伟纪念碑", 40, ["add_treasury = -40", "add_prestige = 5"], ("eu4r_ev_rep_public_monument", 2555)),
            O("简办纪念仪式以省经费", 35, ["add_prestige = 2"], ("eu4r_ev_rep_public_monument", 1460)),
            O("停建纪念碑并赈济贫民", 25, ["add_stability = 1", "add_republican_tradition = 1"]),
        ],
    },
    {
        "num": 4, "title": "元老院资深元老致仕", "picture": "COURT_eventPicture",
        "desc": "服务共和国数十年的资深元老以年迈为由请求致仕，他在元老院与各派之间素有威望。隆重致仕并留其入顾问席，可借其经验稳定政局；若强留其继续任职，又恐老臣精力不济、延误机要。各派都盯着这位老臣离任后留下的空缺与影响。",
        "options": [
            O("隆重致仕并延请入顾问席", 45, ["add_treasury = -25"], ("eu4r_ev_rep_senior_statesman", 2555)),
            O("挽留其继续在元老院任职", 30, ["add_stability = 1"], ("eu4r_ev_rep_senior_statesman", 1460)),
            O("准其退休但不设特别礼遇", 25, ["add_treasury = 10", "add_republican_tradition = -1"]),
        ],
    },
    {
        "num": 5, "title": "银行家承销共和公债", "picture": "ECONOMY_eventPicture",
        "desc": "几家银行愿意承销共和国发行的公债，以未来关税与盐税作担保，换取可观的利息与政策优惠。发行公债能迅速筹集现款，却会加重日后偿付压力；若拒绝举债，眼前的修城与建军计划便无从谈起。",
        "options": [
            O("发行公债并交由银行承销", 40, ["add_treasury = 100", "add_inflation = 0.5"], ("eu4r_ev_rep_public_bond", 2555)),
            O("缩减发债规模以稳妥筹资", 35, ["add_treasury = 40", "add_stability = 1"], ("eu4r_ev_rep_public_bond", 1460)),
            O("拒绝举债坚持量入为出", 25, ["add_republican_tradition = 1"]),
        ],
    },
    {
        "num": 6, "title": "自由港免税特区争议", "picture": "TRADEGOODS_eventPicture",
        "desc": "港口商人与船主联合请愿，要求划出部分码头为自由港，免除进出口税与关税，以吸引各国商船。支持者称免税可带来更多航运与就业，反对者则警告这会冲击本土行会，侵蚀共和国税基。码头上的老商行已开始暗中串联，准备向议会施压。",
        "options": [
            O("设立自由港免税特区", 40, ["add_treasury = -30"], ("eu4r_ev_rep_free_port", 2555)),
            O("仅对部分货类实行免税", 35, ["add_treasury = -15"], ("eu4r_ev_rep_free_port", 1460)),
            O("维持现行关税保护本土行会", 25, ["add_stability = 1"]),
        ],
    },
    {
        "num": 7, "title": "街头政治讽刺版画风行", "picture": "STREET_SPEECH_eventPicture",
        "desc": "版画铺里新近流行起讽刺执政官与元老院的漫画，夸张的笔触让市民捧腹，也让被讽刺者颜面尽失。允许版画自由流通可活跃舆论，却可能削弱执政权威；若查禁，又会被讥为心虚。执政官本人也在私下打听画铺里都画了些什么。",
        "options": [
            O("允许讽刺版画自由流通", 45, ["add_prestige = 5"], ("eu4r_ev_rep_satire", 1825)),
            O("查禁羞辱官员的版画", 30, ["add_stability = 1", "add_republican_tradition = -1"]),
            O("举办讽刺画展并邀请官员观展", 25, ["add_prestige = 2", "add_republican_tradition = 1"], ("eu4r_ev_rep_satire", 1460)),
        ],
    },
    {
        "num": 8, "title": "陪审团司法独立判例", "picture": "ACCUSATION_eventPicture",
        "desc": "一桩牵涉地方权贵的侵吞案中，公民陪审团顶住压力判其有罪，成为共和国司法独立的标志性判例。有人主张将陪审制度推广到更多案件，也有人担忧平民裁断会削弱法条权威。败诉的权贵扬言上诉，全城都在关注案件后续。",
        "options": [
            O("确立陪审团独立判例", 40, ["add_adm_power = -25", "add_corruption = -0.2"], ("eu4r_ev_rep_jury_reform", 2555)),
            O("维持原有审判惯例", 30, ["add_stability = 1", "add_republican_tradition = -1"]),
            O("折中扩大陪审团适用范围", 30, ["add_adm_power = -10"], ("eu4r_ev_rep_jury_reform", 1460)),
        ],
    },
    {
        "num": 9, "title": "执政官财产公开法案争议", "picture": "CORRUPTION_eventPicture",
        "desc": "公民团体提出法案，要求执政官、部长与高级法官每年公开本人及亲族的财产与债务。支持者称这是防止权钱交易的根本之举，反对者则认为这侵犯隐私、助长窥探与诬告之风。议会内外争论不休。",
        "options": [
            O("立法强制公开官员财产", 40, ["add_corruption = -0.3", "add_stability = -1"], ("eu4r_ev_rep_transparency", 2555)),
            O("实行自愿申报与抽查制度", 35, ["add_corruption = -0.1"], ("eu4r_ev_rep_transparency", 1460)),
            O("否决财产公开法案", 25, ["add_stability = 1", "add_corruption = 0.1", "add_republican_tradition = -2"]),
        ],
    },
    {
        "num": 10, "title": "海外领地代表权呼声", "picture": "ELECTION_REPUBLICAN_eventPicture",
        "desc": "海外商站与新并入的边疆行省派来代表，请求在共和国议会中拥有固定席位与表决权。给予代表权可增强边地归属感，却会改变本土选区的主导格局；若拒绝，海外侨民与驻军的不满势必加深。边疆行省甚至扬言要自行推举代表前往首都陈情。",
        "options": [
            O("给予海外领地议会代表权", 40, ["add_adm_power = -25", "add_stability = 1"], ("eu4r_ev_rep_colonial_voice", 2555)),
            O("派遣专员巡视并听取陈情", 35, ["add_dip_power = -25"], ("eu4r_ev_rep_colonial_voice", 1460)),
            O("拒绝代表权并维持本土主导", 25, ["add_stability = -1", "add_republican_tradition = -1"]),
        ],
    },
]


def validate_content(events: list[dict], label: str) -> None:
    for ev in events:
        if len(ev["options"]) != 3:
            raise SystemExit(f"{label}.{ev['num']} must have 3 options")
        if cjk_count(ev["title"]) > 24:
            raise SystemExit(f"{label}.{ev['num']} title too long: {cjk_count(ev['title'])}")
        dlen = cjk_count(ev["desc"])
        if not (80 <= dlen <= 180):
            raise SystemExit(f"{label}.{ev['num']} desc CJK len {dlen} outside 80-180")
        for opt in ev["options"]:
            if cjk_count(opt["name"]) > 32:
                raise SystemExit(f"{label}.{ev['num']} option too long: {opt['name']}")
            if opt["ai"] <= 0:
                raise SystemExit(f"{label}.{ev['num']} non-positive ai chance")
            text = " ".join(opt["effects"])
            if "add_years_of_income" in text:
                raise SystemExit(f"{label}.{ev['num']} uses add_years_of_income")
        if ev["picture"] == "":
            raise SystemExit(f"{label}.{ev['num']} missing picture")


def render_event(ev: dict, ns: str, gate: str, cd_prefix: str, letters: list[str]) -> str:
    cd = f"{cd_prefix}_{ev['num']}"
    lines = [
        "country_event = {",
        f"\tid = {ns}.{ev['num']}",
        f"\ttitle = {ns}.{ev['num']}.t",
        f"\tdesc = {ns}.{ev['num']}.desc",
        f"\tpicture = {ev['picture']}",
        "",
        "\ttrigger = {",
        f"\t\t{gate}",
        "\t\tOR = {",
        f"\t\t\tNOT = {{ has_country_flag = {cd} }}",
        f"\t\t\thad_country_flag = {{ flag = {cd} days = 10950 }}",
        "\t\t}",
    ]
    for extra in ev.get("extra_trigger", []):
        lines.append(f"\t\t{extra}")
    lines += [
        "\t}",
        "\tmean_time_to_happen = {",
        "\t\tmonths = 600",
        "\t}",
        "",
        "\timmediate = {",
        f"\t\tclr_country_flag = {cd}",
        f"\t\tset_country_flag = {cd}",
        "\t}",
        "",
    ]
    for idx, opt in enumerate(ev["options"]):
        lines.append("\toption = {")
        lines.append(f"\t\tname = {ns}.{ev['num']}.{letters[idx]}")
        lines.append(f"\t\tai_chance = {{ factor = {opt['ai']} }}")
        if opt.get("trigger"):
            lines.append("\t\ttrigger = {")
            for trigger in opt["trigger"]:
                lines.append(f"\t\t\t{trigger}")
            lines.append("\t\t}")
        for eff in opt["effects"]:
            lines.append(f"\t\t{eff}")
        if opt["mod"]:
            mod_name, duration = opt["mod"]
            lines += [
                "\t\tadd_country_modifier = {",
                f"\t\t\tname = {mod_name}",
                f"\t\t\tduration = {duration}",
                "\t\t}",
            ]
        lines.append("\t}")
    lines.append("}")
    return "\n".join(lines)


def render_event_file(header: str, ns: str, events: list[dict], gate: str, cd_prefix: str) -> str:
    letters = ["a", "b", "c"]
    parts = [f"# {header}", f"# 命名空间：{ns}", f"namespace = {ns}", ""]
    for ev in events:
        parts.append(render_event(ev, ns, gate, cd_prefix, letters))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def render_modifiers() -> str:
    lines = [
        "# EU4 Rework - 共和制/议会/选举风味事件配套修正（eu4r_ev_ 前缀）",
        "# 由 tools/gen_republic_parliament_flavor.py 生成。",
        "",
    ]
    for key, _name, _desc, values in MODIFIERS:
        lines.append(f"{key} = {{")
        for k, v in values.items():
            lines.append(f"\t{k} = {v}")
        lines.append("}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_loc() -> str:
    lines = ["l_english:", ""]
    for ev_list, ns in (
        (ELECTION_EVENTS, "eu4r_elec"),
        (PARLIAMENT_EVENTS, "eu4r_parl_ev"),
        (REPUBLIC_EVENTS, "eu4r_rep_ev"),
    ):
        lines.append(f" # ===== {ns} 风味事件池 =====")
        for ev in ev_list:
            lines.append(f' {ns}.{ev["num"]}.t:0 "{ev["title"]}"')
            lines.append(f' {ns}.{ev["num"]}.desc:0 "{ev["desc"]}"')
            for idx, opt in enumerate(ev["options"]):
                letter = "abc"[idx]
                lines.append(f' {ns}.{ev["num"]}.{letter}:0 "{opt["name"]}"')
        lines.append("")
    lines.append(" # ===== 配套事件修正 =====")
    for key, name, desc, _values in MODIFIERS:
        lines.append(f' {key}:0 "{name}"')
        lines.append(f' {key}_desc:0 "{desc}"')
    return "\n".join(lines) + "\n"


def main() -> int:
    validate_content(ELECTION_EVENTS, "eu4r_elec")
    validate_content(PARLIAMENT_EVENTS, "eu4r_parl_ev")
    validate_content(REPUBLIC_EVENTS, "eu4r_rep_ev")
    govern_stability(ELECTION_EVENTS, "eu4r_elec")
    govern_stability(PARLIAMENT_EVENTS, "eu4r_parl_ev")
    govern_stability(REPUBLIC_EVENTS, "eu4r_rep_ev")
    assert len(ELECTION_EVENTS) == 15
    assert len(PARLIAMENT_EVENTS) == 15
    assert len(REPUBLIC_EVENTS) == 10
    assert len(MODIFIERS) == 31

    outputs = {
        SOURCE / "events" / "eu4r_election_flavor.txt": render_event_file(
            "EU4 Rework - 选举与竞选风味事件池（15 个）", "eu4r_elec", ELECTION_EVENTS,
            "government = republic", "eu4r_cd_elec"),
        SOURCE / "events" / "eu4r_parliament_flavor.txt": render_event_file(
            "EU4 Rework - 议会制专属风味事件池（15 个）", "eu4r_parl_ev", PARLIAMENT_EVENTS,
            "has_parliament = yes", "eu4r_cd_parl"),
        SOURCE / "events" / "eu4r_republic_flavor.txt": render_event_file(
            "EU4 Rework - 共和制日常治理与宪政风味事件池（10 个）", "eu4r_rep_ev", REPUBLIC_EVENTS,
            "government = republic", "eu4r_cd_rep_ev"),
        SOURCE / "common" / "event_modifiers" / "eu4r_parliament_flavor_modifiers.txt": render_modifiers(),
        SOURCE / "localisation" / "eu4r_republic_flavor_l_english.yml": render_loc(),
    }
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {path}")
    print("Generated 40 events, 31 modifiers and localisation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

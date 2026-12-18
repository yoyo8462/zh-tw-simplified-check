#!/usr/bin/env python3
"""偵測疑似簡體字（字元清單比對的粗略檢查，不是完整的簡繁轉換引擎）。

兩種用法：
1. 命令列：
     python3 check_simplified.py 檔案1 [檔案2 …] [--allow 例外詞.txt]
   支援 .md .txt .csv .json .html .docx .pptx .xlsx；有疑似簡體字時列出字元與行號，結束碼為 1。
2. PostToolUse hook（Claude Code 的 Write|Edit、Codex 的 apply_patch）：不帶參數，從 stdin 讀 hook JSON，只檢查 .md／.txt。

清單只收「只存在於簡體」的常見字；簡繁共用、會誤報的字已移除：
千 系 松 送 糖 硝 泄 咸 弦 郁 症 准 卷 克。
ALLOW_WORDS 是合法的例外（繁體本來就這樣寫的詞）。人名等個人例外請放在例外詞檔：
  --allow 檔案（一行一個詞），或設環境變數 ZH_TW_ALLOW_FILE；hook 模式只讀環境變數。

個人作品，與任職機構無關。這是字元清單比對的粗略檢查，可能誤判或漏判，仍需人工複核。
"""
import json, os, re, sys, zipfile

SIMPLIFIED_ONLY = set(
    "国会说语这为与时后从还没点经现实义问间长门车东关开见让觉号应万无处医儿归汉华团图网"
    "亚严压阳阴隐电达动传导张强战买卖层帮币变标单当党岛灯递独读队对顿罚发饭访飞废费风"
    "冈刚钢岗个给观馆惯广击机积极际剂济计记继纪价监坚舰剑讲阶结洁仅谨进举剧据绝军库夸"
    "块宽亏蜡来蓝篮澜烂劳乐类离历联恋两辆灵龄岭龙楼陆论络马骂满贸没门们梦弥灭难脑鸟农"
    "讨聂宁疟欧盘贫苹凭评齐骑岂启气弃迁签谦钱潜浅抢桥乔侨亲轻请穷区权劝确热认荣软锐洒"
    "伞丧扫杀晒设审声胜圣师湿诗识势释视试寿书属术树数帅双谁顺说诉岁孙缩锁态摊贪谈叹汤"
    "涛腾题体铁厅听铜统头蜕弯湾顽违围维伟伪卫温闻稳务误习戏细虾峡侠狭吓厦鲜贤闲线宪响"
    "项销晓协写兴绣虚须许续选询寻训讯逊鸦鸭哑烟盐养样药页议艺异译拥优忧邮犹鱼渔誉园远"
    "愿约跃钥运杂载则泽贼择债毡涨账赵针侦诊镇挣睁郑证织职执纸挚帜质钟终种众专转赚装状"
    "浊资总纵组钻险"
    "简财产贷银汇赠遗纳税额话业办规条县邻"  # 稅務常用字
    # 另用 OpenCC STCharacters 補 1,850 字：
    # 取「簡體≠繁體、本身不是任何繁體字、在 GB2312 常用字內」的字；Big5 也收的 33 字逐字判斷，
    # 只收台灣不會用的 21 字（吨坏复并忏怀惊扑扰昵构泞洼痒篱肮茧虮蚕触赶）。
    # 不收（台灣也合法）：叁（大寫數字）猫 凄 庄 怜 恒 栖 炖 瓮 羡 肴 虱 雇 霉；
    # 于 余 杰 岳 游 峰 云 范 么 里 干 只 台 系 本來就不在清單。
    # 「后」留在清單（以后、之后、然后是最常見的簡體錯字），繁體合法詞放在 ALLOW_WORDS。
    "丛丝丢临丽乌乡乱争亩亵亿仑仓仪伛伤伥伦伧伫佥侣侥侧侩侪侬俣俦俨俩俪俭倾偬偻偾偿傥傧储傩兑兖兰兹兽冁内册冯冲决况冻净凉减凑"
    "凛凤凫凯凿刍刘创删别刭刹刽刿剀剐剥劢励劲勋匀匦匮卢卤卧却卺厉厌厍厕厢厣厨厩厮参叙叠叽吕吗吴呐呒呓呕呖呗员呙呛呜咏咙咛咝咤"
    "哒哓哔哕哗哙哜哝哟唛唠唢唤啧啬啭啮啸喷喽喾嗫嗳嘘嘤嘱噜嚣囱囵圆圹场坛坜坝坞坟坠垄垅垆垒垦垩垫垭垲垴埘埙埚堑堕墙壮壳壶备够"
    "夹夺奁奂奋奖奥妆妇妈妩妪妫姗姹娄娅娆娇娈娱娲娴婴婵婶媪嫒嫔嫱嬷学孪宝宠宫宾寝将尔尘尝尧尴尽屉届屡屦屿岖岘岚岽岿峄峤峥峦崂"
    "崃崭嵘嵝巅巩巯帏帐带帧帱帻帼幂庆庐庑庙庞廪弑弪弹录彦彻径徕忆忾怂怃怄怅怆怼怿恳恶恸恹恺恻恼恽悦悫悬悭悯惧惨惩惫惬惭惮愠愤"
    "愦慑懑懒懔戆戋戗戬户扩扪扬抚抛抟抠抡护报担拟拢拣拦拧拨挛挝挞挟挠挡挢挤挥捞损捡换捣掳掴掷掸掺掼揽揿搀搁搂搅携摄摅摆摇摈撄"
    "撑撵撷撸撺擞攒敌敛斋斓斩断旧旷昙昼显晋晔晕晖暂暧杨杩枞枢枣枥枧枨枪枫枭柠柽栀栅栈栉栊栋栌栎栏栾桠桡桢档桤桦桧桨桩检棂椁椟"
    "椠椤椭榄榇榈榉槛槟槠横樯樱橥橱橹橼檩欢欤歼殁殇残殒殓殚殡殴毁毂毕毙毵氇氢氩氲汹沟沣沤沥沦沧沩沪泪泶泷泸泺泻泼泾浃浆浇浈测"
    "浍浏浑浒浓浔涝涞涟涠涡涣涤润涧涩渊渌渍渎渐渑渖渗溃溅溆滗滚滞滟滠滢滤滥滦滨滩潆潇潋潍潴濑濒灏灾灿炀炉炜炝炼炽烁烃烛烦烧烨"
    "烩烫烬焕焖焘爱爷牍牦牵牺犊犷犸狈狞狮狯狰狱狲猃猎猕猡猪猬献獭玑玛玮环玺珐珑珲琏琐琼瑶瑷璎瓒瓯画畅畴疖疗疠疡疬疮疯疱疴痈痉"
    "痖痨痪痫瘅瘗瘘瘪瘫瘾瘿癞癣癫皑皱皲盏盖盗眍眦睐睑瞒瞩矫矶矾矿砀码砖砗砚砜砺砻砾础硕硖硗硷碍碛碜碱礼祢祯祷祸禀禄禅秃秆称秽"
    "稆稣穑窃窍窑窜窝窥窦窭竖竞笃笋笔笕笺笼笾筚筛筝筹箦箧箨箩箪箫篑篓簖籁籴籼粜粝粤粪粮糁糇糍紧絷纟纠纡红纣纤纥级纨纩纫纬纭纯"
    "纰纱纲纶纷纹纺纽纾绀绁绂练绅绉绊绋绌绍绎绐绑绒绔绕绗绘绚绛绞绠绡绢绥绦绨绩绪绫绮绯绰绱绲绳绵绶绷绸绺绻综绽绾绿缀缁缂缃缄"
    "缅缆缇缈缉缋缌缍缎缏缑缒缓缔缕编缗缘缙缚缛缜缝缟缠缡缢缣缤缥缦缧缨缪缫缬缭缮缯缰缱缲缳缴缵罂罗罢罴羁羟翘耢耧耸耻聋聍聩聪"
    "肃肠肤肾肿胀胁胆胧胨胪胫胶脉脍脏脐脓脔脚脱脶脸腭腻腼腽膑舆舣舱舻艰艳节芈芗芜芦苁苇苈苋苌苍苎苏茎茏茑茔茕荆荚荛荜荞荟荠荡"
    "荤荥荦荧荨荩荪荫荬荭荮莅莱莲莳莴莶获莸莹莺莼萝萤营萦萧萨葱蒇蒉蒋蒌蓟蓠蓣蓥蓦蔷蔹蔺蔼蕲蕴薮藓蘖虏虑虬虽虿蚀蚁蚂蚬蛊蛎蛏蛮"
    "蛰蛱蛲蛳蛴蜗蝇蝈蝉蝼蝾螨衅衔补衬衮袄袅袜袭裆裢裣裤裥褛褴觅觇览觊觋觌觎觏觐觑觞觯誊讠订讣讥讦讧讪讫讳讴讵讶讷讹讼讽诀诂诃"
    "诅诈诋诌词诎诏诒诓诔诖诘诙诚诛诜诞诟诠诡诣诤该详诧诨诩诫诬诮诰诱诲诳诵诶诸诹诺诼诽课诿谀谂调谄谅谆谇谊谋谌谍谎谏谐谑谒谓"
    "谔谕谖谗谘谙谚谛谜谝谟谠谡谢谣谤谥谧谩谪谫谬谭谮谯谰谱谲谳谴谵谶贝贞负贡责败货贩贬购贮贯贰贱贲贳贴贵贶贺贻贽贾贿赀赁赂赃"
    "赅赆赇赈赉赊赋赌赍赎赏赐赓赔赕赖赘赙赛赜赝赞赡赢赣趋趱趸跄跞践跷跸跹跻踌踪踬踯蹑蹒蹰蹿躏躜躯轧轨轩轫轭轮轰轱轲轳轴轵轶轷"
    "轸轹轺轼轾轿辁辂较辄辅辇辈辉辊辋辍辎辏辐辑输辔辕辖辗辘辙辚辞辩辫边辽过迈连迟迩迳迹逦逻遥邓邝邬邹邺郏郐郓郦郧郸酝酱酽酾酿"
    "鉴銮錾钅钆钇钉钊钋钌钍钎钏钐钒钓钔钕钗钙钚钛钜钝钞钠钡钣钤钦钧钨钩钪钫钬钭钮钯钰钲钳钴钵钶钷钸钹钺钼钽钾钿铀铂铃铄铅铆铈"
    "铉铊铋铌铍铎铐铑铒铕铖铗铘铙铛铝铞铟铠铡铢铣铤铥铧铨铩铪铫铬铭铮铯铰铱铲铳铴铵铷铸铹铺铼铽链铿锂锃锄锅锆锇锈锉锊锋锌锍锎"
    "锏锑锒锓锔锕锖锗锘错锚锛锝锞锟锡锢锣锤锥锦锨锩锪锫锬锭键锯锰锱锲锴锵锶锷锸锹锺锻锼锾锿镀镁镂镄镅镆镉镊镌镍镎镏镐镑镒镓镔"
    "镖镗镘镙镛镜镝镞镟镡镢镣镤镥镦镧镨镩镪镫镬镭镯镰镱镲镳镶闩闪闫闭闯闰闱闳闵闶闷闸闹闺闼闽闾阀阁阂阃阄阅阆阈阉阊阋阌阍阎阏"
    "阐阑阒阔阕阖阗阙阚阵陇陈陉陕陧陨随隶隽雏雠雳雾霁霭靓静靥鞑鞒鞯鞲韦韧韩韪韫韬韵顶顷顸顼顾颀颁颂颃预颅领颇颈颉颊颌颍颏颐频"
    "颓颔颖颗颚颛颜颞颟颠颡颢颤颥颦颧飑飒飓飕飘飙飚飨餍饣饥饧饨饩饪饫饬饮饯饰饱饲饴饵饶饷饺饼饽饿馀馁馄馅馇馈馊馋馍馏馐馑馒馓"
    "馔馕驭驮驯驰驱驳驴驵驶驷驸驹驺驻驼驽驾驿骀骁骄骅骆骇骈骊骋验骏骐骒骓骖骗骘骚骛骜骝骞骟骠骡骢骣骤骥骧髅髋髌鬓魇魉鱿鲁鲂鲅"
    "鲆鲇鲈鲋鲍鲎鲐鲑鲒鲔鲕鲚鲛鲞鲟鲠鲡鲢鲣鲤鲥鲦鲧鲨鲩鲫鲭鲮鲰鲱鲲鲳鲴鲵鲶鲷鲸鲺鲻鲼鲽鳃鳄鳅鳆鳇鳊鳋鳌鳍鳎鳏鳐鳓鳔鳕鳖鳗鳘鳙"
    "鳜鳝鳞鳟鳢鸠鸡鸢鸣鸥鸨鸩鸪鸫鸬鸯鸱鸲鸳鸵鸶鸷鸸鸹鸺鸽鸾鸿鹁鹂鹃鹄鹅鹆鹇鹈鹉鹊鹋鹌鹎鹏鹑鹕鹗鹘鹚鹛鹜鹞鹣鹤鹦鹧鹨鹩鹪鹫鹬鹭"
    "鹰鹱鹳鹾麦麸黄黉黩黪黾鼋鼍鼹齑齿龀龃龅龆龇龈龉龊龋龌龚龛龟吨坏复并忏怀惊扑扰昵构泞洼痒篱肮茧虮蚕触赶"
)
# 簡體與日文新字體共用的字：同一行有假名（日文引文）時不報，避免「土地残余法」這類日文原文誤報
JP_SHARED = set("万与乱争会体党内写刹励匀区医却参双叙号嘘嘱国堕壮声奥学宝寝寿将尽届属峡弥弯当彦径恋悦惨担挟掴数断旧昼晋条来枢楼横欧残殴没沪浅涛温湾湿滞潜灯炉点状独狭献画盗礼祷禄禅称税窃胆脚脱芦茎莱葱蒋虚蚕蛮装触誉践辞随静麦黄")
KANA = re.compile(r"[\u3040-\u30ff]")
ALLOW_WORDS = ["夸父",  # 神話人物夸父，繁體本來就寫「夸」
               "皇后", "后里", "王后", "太后", "后妃", "后土", "后羿", "天后", "影后", "歌后", "后冠", "母后",  # 「后」的繁體合法詞
               "拮据", "胜肽", "鄉愿"]  # 据、胜、愿 的繁體合法詞


def load_allow_file(path):
    """例外詞檔：一行一個詞，# 開頭為註解。"""
    if not path or not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.split("#", 1)[0].strip()
            if w and w not in ALLOW_WORDS:
                ALLOW_WORDS.append(w)
TEXT_EXT = {".md", ".txt", ".csv", ".json", ".html", ".htm", ".tsv"}
OFFICE_PARTS = {".docx": r"word/(document|header\d*|footer\d*|footnotes|comments)\.xml$",
                ".pptx": r"ppt/(slides/slide\d+|notesSlides/notesSlide\d+)\.xml$",
                ".xlsx": r"xl/(sharedStrings|worksheets/sheet\d+)\.xml$"}


def read_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_EXT:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    if ext in OFFICE_PARTS:
        z = zipfile.ZipFile(path)
        parts = sorted(n for n in z.namelist() if re.match(OFFICE_PARTS[ext], n))
        xml = "\n".join(z.read(n).decode("utf-8", "ignore") for n in parts)
        xml = re.sub(r"</(w:p|a:p|si|row)>", "\n", xml)
        return re.sub(r"<[^>]+>", "", xml)
    return None


def find_simplified(text):
    for w in ALLOW_WORDS:
        text = text.replace(w, "")
    hits = {}
    for i, line in enumerate(text.splitlines(), 1):
        jp_line = bool(KANA.search(line))
        for ch in line:
            if ch in SIMPLIFIED_ONLY and not (jp_line and ch in JP_SHARED):
                hits.setdefault(ch, []).append(i)
    return hits


def cli(paths):
    bad = 0
    for p in paths:
        try:
            text = read_text(p)
        except Exception as e:
            print(f"✗ 無法讀取 {p}：{e}")
            bad = 1
            continue
        if text is None:
            print(f"－ 略過 {p}（不支援的格式）")
            continue
        hits = find_simplified(text)
        if hits:
            bad = 1
            detail = "、".join(f"{ch}（第 {','.join(map(str, ln[:5]))} 行）" for ch, ln in sorted(hits.items()))
            print(f"⚠️ {p}：疑似簡體字 {len(hits)} 個：{detail}")
        else:
            print(f"✓ {p}：沒有發現疑似簡體字")
    return bad


def hook():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    ti, tr = data.get("tool_input") or {}, data.get("tool_response") or {}
    if not isinstance(tr, dict):  # Codex 的 tool_response 是字串
        tr = {}
    path = ti.get("file_path") or tr.get("filePath")
    if path:
        paths = [path]
    else:
        # Codex apply_patch：tool_input.command 是 patch 文字，檔名在「*** Add File:」這類行，相對於 cwd
        patch = ti.get("command") if isinstance(ti.get("command"), str) else ""
        found = re.findall(r"^\*\*\* (?:Add File|Update File|Move to): (.+)$", patch, re.M)
        paths = [os.path.join(data.get("cwd") or "", p.strip()) for p in found]
    hits = set()
    for p in paths:
        if os.path.splitext(p)[1].lower() not in (".md", ".txt") or not os.path.exists(p):
            continue
        try:
            found = find_simplified(read_text(p) or "")
        except Exception:
            continue
        if found:
            hits |= set(found)
            path = p
    if hits:
        sample = "".join(sorted(hits)[:30])
        print(json.dumps({
            "decision": "block",
            "reason": (f"這份檔案（{path}）偵測到疑似簡體字：{sample}。請確認是否誤植，並改為繁體字後再寫入。"
                       "（此為字元清單比對的粗略檢查，可能有誤判或漏判，僅供提醒，仍需人工複核）"),
            "systemMessage": f"⚠️ 偵測到疑似簡體字（{len(hits)} 個不同字元），已提示 agent 修正",
        }, ensure_ascii=False))


if __name__ == "__main__":
    load_allow_file(os.environ.get("ZH_TW_ALLOW_FILE"))
    args = sys.argv[1:]
    if "--allow" in args:
        i = args.index("--allow")
        if i + 1 >= len(args):
            sys.exit("--allow 後面要接例外詞檔路徑")
        load_allow_file(args[i + 1])
        del args[i:i + 2]
    if args:
        sys.exit(cli(args))
    hook()

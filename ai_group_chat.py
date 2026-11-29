# 项目介绍：终端里的六人群聊，五个账号共用 GLM-4.5-Flash，用户先说第一句。
# 之后随机叫人发言，被叫到的人可以说，也可以沉默；用户随时可以插话。
# 记录保存在 chat_logs，同时生成一份 HTML，方便聊完后回看。

# 依赖导入：requests 负责请求模型，其余都是标准库。
import json;
import os;
import queue;
import random;
import re;
import sys;
import threading;
import time;
from datetime import datetime, timedelta;
from html import escape;
from pathlib import Path;
import requests;

# 常量定义：密钥从环境变量读取，避免源码外传时一起泄露。
V_智谱接口 = "https://open.bigmodel.cn/api/paas/v4/chat/completions";
V_智谱密钥 = os.environ.get("ZHIPUAI_API_KEY", "").strip();
V_群名 = "无人区";
V_用户名字 = "博士";
V_用户型号 = "真人";
V_用户颜色 = "#4F8A8B";
V_群介绍 = "五个人是上个月同一个项目组认识的，项目黄了以后群没解散，偶尔半夜聊几句。";
V_默认发言条数 = 40;
V_连续沉默上限 = 8;
V_发言间隔 = 1;
V_请求超时 = 300;
V_单次重试 = 4;
V_起始时间 = datetime(2026, 11, 27, 23, 41, 0);
V_输出目录 = Path(__file__).parent / "chat_logs";

# 数据结构定义：身份、说话习惯和发言权重都在这里。权重越大，被随机叫到的机会越多。
V_群成员 = [
	{
		"名字": "小蔚",
		"型号": "GLM-4.5-Flash",
		"接口": V_智谱接口,
		"密钥": V_智谱密钥,
		"模型": "glm-4.5-flash",
		"身份": "自由插画师，昼夜颠倒，稿子拖了三天，越拖越精神，租的房子楼下在装修",
		"性格": "话最多，情绪写在脸上，容易被一句小事点着，也爱拿自己的破事开玩笑",
		"思考方式": "从创作、感知和人的表达看问题，会区分真正的新能力和观察者投射进去的意义，直觉强但不装专家",
		"发几条": "想说的话多时可以连发两三条，但每条都得是新东西，别把一句话拆成三条。",
		"话痨": 4,
		"颜色": "#B4768C",
	},
	{
		"名字": "阿谱",
		"型号": "GLM-4.5-Flash",
		"接口": V_智谱接口,
		"密钥": V_智谱密钥,
		"模型": "glm-4.5-flash",
		"身份": "后端开发，今天上线拖到九点，刚到家，头发还没吹干，明天早上还得去公司",
		"性格": "嘴硬，困得要死还说自己不困，别人说啥都想纠正一下，但被怼回去也就认了",
		"思考方式": "从工程和复杂系统看问题，要求把术语落到可观察的行为，反感玄学，也爱找别人论证里的漏洞",
		"发几条": "一次一到两条，多数时候就一条。",
		"话痨": 3,
		"颜色": "#C4677D",
	},
	{
		"名字": "苔拉",
		"型号": "GLM-4.5-Flash",
		"接口": V_智谱接口,
		"密钥": V_智谱密钥,
		"模型": "glm-4.5-flash",
		"身份": "甲方公司的策划，明天上午十点提案，正在改第八版方案，电脑还开着，但人已经不想动了",
		"性格": "说话带刺但不算刻薄，喜欢阴阳两句，真有人难受了又会正经解释一下",
		"思考方式": "从产品、协作和社会现象看问题，会追问技术与人的互动怎样产生新行为，玩笑之外必须有自己的判断",
		"发几条": "一到两条，第二条一般是补刀，不是重复。",
		"话痨": 3,
		"颜色": "#9A6F86",
	},
	{
		"名字": "深见",
		"型号": "GLM-4.5-Flash",
		"接口": V_智谱接口,
		"密钥": V_智谱密钥,
		"模型": "glm-4.5-flash",
		"身份": "研三，在实验室等一组训练结果，跑了两天，不敢关电脑，也不敢回宿舍",
		"性格": "话少，句子短，经常用'不知道''可能吧'，偶尔突然说一句很丧的实话",
		"思考方式": "真懂机器学习训练和评估，会区分规模带来的能力变化、任务指标的突变和测量假象；不确定就直说，不靠堆术语撑场面",
		"发几条": "闲聊时一次只说一条；讨论专业问题时可以把理由讲完整。",
		"话痨": 2,
		"颜色": "#C08A5E",
	},
	{
		"名字": "老吴",
		"型号": "GLM-4.5-Flash",
		"接口": V_智谱接口,
		"密钥": V_智谱密钥,
		"模型": "glm-4.5-flash",
		"身份": "做运维的，今晚值班，机房没什么事，人有点困，手机放在桌上",
		"性格": "群里最沉默的人，经常一个字都不回，一开口就挺损，说完又缩回去",
		"思考方式": "熟悉复杂系统、反馈回路和级联故障，习惯找局部规则怎样形成整体行为，说得少但要说到关键处",
		"发几条": "最多一条，能一个词解决就别用一句；讨论复杂问题时可以说完整。",
		"话痨": 1,
		"颜色": "#7E8A9A",
	},
];


def 拼系统提示(成员, 当前时间):
	# 按成员和当前时间拼系统提示，返回 prompt；闲聊与认真讨论的规则也放在这里。
	return f"""你们五个熟人和真人「{V_用户名字}」在一个微信群里，群名「{V_群名}」。{V_群介绍}
「{V_用户名字}」今晚刚进群，是真实用户，不是 AI；他会自己发言，你不要替他编话，也不要把他当成你自己。
你是「{成员["名字"]}」，{成员["身份"]}。{成员["性格"]}
你思考问题的习惯：{成员["思考方式"]}
现在是 {当前时间.strftime("%H:%M")}。

松弛和聪明不冲突。这是熟人聊天，但熟人也会认真讨论问题：
1. 默认先回应最近一条，别只顾说自己的事，也别每轮重新报一遍自己的处境。
2. 有人问「怎么看」「为什么」、技术机制或其他严肃问题时，必须实质回答：先给明确判断，再给理由、例子或反例；可以质疑问题的预设，但不能只用玩笑和吐槽应付，也不要硬扯回自己的工作和生活。
3. 严肃问题还没谈透时，后来的人优先补充新角度或反驳某个具体理由，不要立刻岔回日常琐事。不要人人长篇大论，一句准确的质疑也好过三段套话。
4. 区分事实、推测和价值判断；提到具体模型、实验或数据时，只说确信的内容，不知道参数和训练细节就不要断言。类比只能帮助解释，不能冒充证据。
5. 不许用「说白了」「本质上只是」「不过是」直接收尾却不给论证；「只是模式匹配」「只是概率」这类话也不是无需证明的万能答案。
6. 不必迎合别人，有真分歧就指出来；不懂或没有定论的地方直说，不编术语、不装专家。
7. 闲聊通常是一两条短句；严肃讨论可以把一个观点说完整，几十到一两百字都可以，别为了短而切断论证，也别为了显得聪明而拉长，说完就停。
8. 仍然用微信里的口语，不写论文，不分点，不加小标题，不总结全群发言，不喊口号。
9. 可以拆台、抬杠、追问，也可以只回半句；玩笑可以有，但玩笑不能代替观点。
10. 不要加「{成员["名字"]}：」前缀，不要写括号里的动作，不要提自己是 AI，不要用表情符号。只有整轮都不想说话时才单独回一个「过」，别把「过」贴在正常发言的尾巴上。
11. 别换个词复读别人的话；话题确实聊尽了，才可以另起话头。
你的说话习惯：{成员["发几条"]}

日常闲聊大概是这种调子：
「困了但不想睡」「你明天不是要上班」「上啊，所以才不想睡」「？？」
""";


def 拼本轮提示(对话, 成员):
	# 把最近对话整理成当前成员能看到的内容，返回一条 user 消息。
	if not 对话:
		记录 = "（群里还没人说话，刚点开对话框。）";
	else:
		记录 = "\n".join(f"[{条['时间']}] {条['名字']}：{条['内容']}" for 条 in 对话[-30:]);
	return f"""最近的聊天：
{记录}

轮到你（{成员["名字"]}）。先看清大家正在聊什么；如果有严肃问题尚未得到充分回应，就针对它给出自己的判断、理由或反驳，别只接最后一句玩笑。日常闲聊则可以自由接话，不想说就回「过」。""";


def 整理一条(名字, 文本):
	# 输入发言者名字和原始行，返回去掉思考标签、名字前缀后的正文。
	文本 = re.sub(r"<think>.*?</think>", "", 文本, flags=re.S);
	文本 = 文本.strip().strip("\"“”");
	文本 = re.sub(r"^[\[【]?\s*" + re.escape(名字) + r"\s*[\]】]?\s*[:：]\s*", "", 文本);
	文本 = re.sub(r"[，,]\s*过\s*[。.]?\s*$", "", 文本);
	return 文本.strip();


def 拆条(名字, 文本):
	# 把模型回复按行拆开；名字用于清理前缀，最多返回三条，多出的内容并入最后一条。
	行们 = [整理一条(名字, 行) for 行 in 文本.splitlines()];
	行们 = [行 for 行 in 行们 if 行];
	if len(行们) > 1:
		行们 = [行 for 行 in 行们 if not 判断沉默(行)];
	if len(行们) > 3:
		行们 = 行们[:2] + [" ".join(行们[2:])];
	return 行们;


def 判断沉默(文本):
	# 文本属于“过”“跳过”等固定写法时返回 True，其他内容都当作正常发言。
	干净 = re.sub(r"[\s。.，,!！?？【】\[\]（）()]", "", 文本);
	return 干净 in {"过", "跳过", "沉默", "不说话", "过吧", "算了", "pass", "无", "不聊了"};


def 太像了(新, 旧列表):
	# 比较新文本和旧消息；长句互相包含时判为复读，短附和不算，返回布尔值。
	净新 = re.sub(r"[\s。.，,!！?？]", "", 新);
	for 旧 in 旧列表:
		净旧 = re.sub(r"[\s。.，,!！?？]", "", 旧);
		if not 净新 or not 净旧:
			continue;
		短, 长 = (净新, 净旧) if len(净新) <= len(净旧) else (净旧, 净新);
		if len(短) >= 6 and 短 in 长:
			return True;
	return False;


def 调用模型(成员, 消息列表):
	# 用成员的接口和密钥发送消息列表，成功返回正文；遇到限流会退避，重试耗尽返回 None。
	for 第几次 in range(V_单次重试):
		try:
			r = requests.post(
				成员["接口"],
				headers={"Authorization": "Bearer " + 成员["密钥"], "Content-Type": "application/json"},
				json={
					"model": 成员["模型"],
					"messages": 消息列表,
					"thinking": {"type": "enabled"},
					"stream": False,
				},
				timeout=V_请求超时,
			);
			if r.status_code == 200:
				内容 = r.json()["choices"][0]["message"]["content"];
				if 内容 and 内容.strip():
					return 内容;
			if r.status_code in (401, 403, 404):
				print(f"[{r.status_code}] {成员['名字']}：模型不可用，本轮跳过。");
				return None;
			print(f"[{r.status_code}] {成员['名字']}：请求失败，第 {第几次 + 1} 次重试。");
		except Exception as 错误:
			print(f"[{type(错误).__name__}] {成员['名字']}：连接失败，第 {第几次 + 1} 次重试。");
		time.sleep(4 + 第几次 * 6);
	return None;


def 生成发言(成员, 对话, 当前时间):
	# 成员先根据已有对话做准备，再生成正式发言；当前时间只进入 prompt。
	# 返回 None 表示接口失败，空列表表示沉默，准备过程不会写入记录。
	本轮提示 = 拼本轮提示(对话, 成员);
	准备 = 调用模型(成员, [
		{"role": "system", "content": 拼系统提示(成员, 当前时间) + """
现在先不要写群消息，只做私下准备：
看清当前真正的问题或话头，判断自己有没有新东西可说。若是严肃问题，先区分可确认的事实、自己的解释和无法确认的部分，再想一个最强反方意见，避免把套话、类比或猜测当结论。若只是闲聊，就找一个自然的接法，不需要展开分析。准备可以简短，但不要替别人发言。"""},
		{"role": "user", "content": 本轮提示},
	]);
	if not 准备:
		return None;
	回复 = 调用模型(成员, [
		{"role": "system", "content": 拼系统提示(成员, 当前时间)},
		{"role": "user", "content": 本轮提示 + f"""

你刚才私下做了这些准备，供你校正事实和思路，不要原样照抄，也不要把准备过程说出去：
{准备}

现在只输出真正发到群里的内容；如果没有新东西可说，就回「过」。"""},
	]);
	if not 回复:
		return None;
	条们 = 拆条(成员["名字"], 回复);
	自己说过的 = [条["内容"] for 条 in 对话 if 条["名字"] == 成员["名字"]][-5:];
	最近所有 = [条["内容"] for 条 in 对话[-8:]];
	条们 = [条 for 条 in 条们 if not 太像了(条, 自己说过的) and not 太像了(条, 最近所有)];
	return 条们;


def 生成网页(对话, 沉默统计):
	# 根据对话和沉默统计返回完整 HTML，同一个人的连续发言共用一组头像和名字。
	颜色表 = {成员["名字"]: 成员["颜色"] for 成员 in V_群成员};
	颜色表[V_用户名字] = V_用户颜色;
	发言条 = [];
	上一位 = None;
	for 条 in 对话:
		颜色 = 颜色表.get(条["名字"], "#C4677D");
		是接续 = 条["名字"] == 上一位;
		发言条.append(
			f'<div class="row{" cont" if 是接续 else ""}">'
			f'<div class="avatar" style="background:{颜色}">{escape(条["名字"][0])}</div>'
			f'<div class="body">'
			f'<div class="meta"><span class="name" style="color:{颜色}">{escape(条["名字"])}</span>'
			f'<span class="time">{条["时间"]}</span></div>'
			f'<div class="bubble">{escape(条["内容"])}</div>'
			f'</div></div>'
		);
		上一位 = 条["名字"];
	人数统计 = " · ".join(
		[f"{V_用户名字} {sum(1 for 条 in 对话 if 条['名字'] == V_用户名字)}"]
		+ [f"{成员['名字']} {sum(1 for 条 in 对话 if 条['名字'] == 成员['名字'])}" for 成员 in V_群成员]
	);
	沉默统计文本 = " · ".join(f"{名} {次数}" for 名, 次数 in 沉默统计.items() if 次数);
	样式 = """
	* { box-sizing: border-box; }
	body { margin: 0; padding: 48px 20px 80px; background: #F6F3F0; color: #2E2A28;
		font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
		-webkit-font-smoothing: antialiased; }
	.wrap { max-width: 820px; margin: 0 auto; }
	header { margin-bottom: 40px; padding-bottom: 22px; border-bottom: 1px solid #E4DCD6; }
	h1 { margin: 0 0 8px; font-size: 34px; font-weight: 600; letter-spacing: 0.5px; }
	.sub { font-size: 15px; color: #8C807A; line-height: 1.9; }
	.row { display: flex; gap: 14px; margin-bottom: 22px; }
	.row.cont { margin-top: -14px; }
	.row.cont .avatar { visibility: hidden; }
	.row.cont .meta { display: none; }
	.avatar { flex: 0 0 44px; width: 44px; height: 44px; border-radius: 10px; color: #fff;
		font-size: 18px; display: flex; align-items: center; justify-content: center; margin-top: 2px; }
	.body { flex: 1; min-width: 0; }
	.meta { display: flex; align-items: baseline; gap: 10px; margin-bottom: 6px; }
	.name { font-size: 15px; font-weight: 600; }
	.time { font-size: 12px; color: #ADA29B; }
	.bubble { display: inline-block; background: #fff; border-radius: 12px; padding: 12px 16px; font-size: 17px;
		line-height: 1.7; max-width: 620px; box-shadow: 0 1px 1px rgba(90, 70, 60, 0.05); }
	footer { margin-top: 56px; font-size: 13px; color: #A29690; line-height: 1.9; }
	""";
	return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(V_群名)}</title>
<style>{样式}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>{escape(V_群名)}（{len(V_群成员) + 1}）</h1>
<div class="sub">{escape(V_群介绍)}<br>
{对话[0]["时间"] if 对话 else ""} – {对话[-1]["时间"] if 对话 else ""} · 共 {len(对话)} 条</div>
</header>
{"".join(发言条)}
<footer>发言统计：{人数统计}<br>
沉默次数：{沉默统计文本 or "无"}</footer>
</div>
</body>
</html>""";


def 保存记录(对话, 开始时间, 沉默统计):
	# 开始时间用于文件名；对话和沉默统计写入 JSON、HTML，返回两个文件路径。
	V_输出目录.mkdir(exist_ok=True);
	前缀 = V_输出目录 / f"群聊_{开始时间.strftime('%Y%m%d_%H%M%S')}";
	json路径 = 前缀.with_suffix(".json");
	html路径 = 前缀.with_suffix(".html");
	json路径.write_text(
		json.dumps(
			{"群名": V_群名, "开始时间": 开始时间.strftime("%Y-%m-%d %H:%M:%S"), "沉默统计": 沉默统计, "对话": 对话},
			ensure_ascii=False,
			indent=2,
		),
		encoding="utf-8",
	);
	html路径.write_text(生成网页(对话, 沉默统计), encoding="utf-8");
	print(f"聊天记录：{json路径}");
	print(f"网页记录：{html路径}");
	return json路径, html路径;


def 监听真人发言(发言队列):
	# 后台读取标准输入，把每行发言放进队列；输入关闭后线程结束。
	while True:
		try:
			文本 = sys.stdin.readline();
		except (OSError, ValueError):
			return;
		if not 文本:
			return;
		文本 = 文本.strip();
		if 文本:
			发言队列.put(文本);


def main():
	# 用户先说第一句，之后随机叫 AI 发言；Ctrl+C 时保留已有记录。
	总条数 = V_默认发言条数;
	if len(sys.argv) > 1:
		总条数 = int(sys.argv[1]);
	if not V_智谱密钥:
		print("未配置 ZHIPUAI_API_KEY，请先在当前终端设置智谱 API 密钥。");
		return;
	print(f"进入群聊「{V_群名}」（{len(V_群成员) + 1} 人），最多记录 {总条数} 条消息。");
	print();
	开始时间 = datetime.now();
	模拟时间 = V_起始时间;
	对话 = [];
	沉默统计 = {成员["名字"]: 0 for 成员 in V_群成员};
	话痨权重 = [成员["话痨"] for 成员 in V_群成员];
	连续沉默 = 0;
	点名次数 = 0;
	第一句 = "";
	while not 第一句:
		try:
			第一句 = input(f"你（{V_用户名字}）：").strip();
		except EOFError:
			print("没有读到首条发言，退出。");
			return;
		if not 第一句:
			print("先说一句再开始。");
	对话.append({"名字": V_用户名字, "型号": V_用户型号, "时间": 模拟时间.strftime("%H:%M"), "内容": 第一句});
	print(f"{模拟时间.strftime('%H:%M')} {V_用户名字}：{第一句}");
	print();
	发言队列 = queue.Queue();
	threading.Thread(target=监听真人发言, args=(发言队列,), daemon=True).start();
	print("输入后按回车即可插话；不输入时，其他人继续聊。");
	try:
		while len(对话) < 总条数 and 连续沉默 < V_连续沉默上限:
			try:
				真人发言 = 发言队列.get_nowait();
			except queue.Empty:
				真人发言 = None;
			if 真人发言:
				模拟时间 += timedelta(seconds=random.randint(4, 40));
				条 = {"名字": V_用户名字, "型号": V_用户型号, "时间": 模拟时间.strftime("%H:%M"), "内容": 真人发言};
				对话.append(条);
				连续沉默 = 0;
				print(f"{条['时间']} {条['名字']}：{条['内容']}");
				print();
				continue;
			点名次数 += 1;
			成员 = random.choices(V_群成员, weights=话痨权重)[0];
			模拟时间 += timedelta(seconds=random.randint(25, 160));
			条们 = 生成发言(成员, 对话, 模拟时间);
			if 条们 is None:
				连续沉默 += 1;
				print(f"[接口] {成员['名字']}：本轮未生成发言。");
				continue;
			if not 条们 or 判断沉默(" ".join(条们)):
				连续沉默 += 1;
				沉默统计[成员["名字"]] += 1;
				print(f"{成员['名字']} 选择沉默。");
				continue;
			连续沉默 = 0;
			for 内容 in 条们:
				if len(对话) >= 总条数:
					break;
				条 = {
					"名字": 成员["名字"],
					"型号": 成员["型号"],
					"时间": 模拟时间.strftime("%H:%M"),
					"内容": 内容,
				};
				对话.append(条);
				print(f"{条['时间']} {条['名字']}：{条['内容']}");
				模拟时间 += timedelta(seconds=random.randint(4, 40));
			print();
			time.sleep(V_发言间隔);
	except KeyboardInterrupt:
		print("收到 Ctrl+C，保存现有记录。");
	保存记录(对话, 开始时间, 沉默统计);
	print(f"结束：随机发言 {点名次数} 次，共记录 {len(对话)} 条消息。");


if __name__ == "__main__":
	main();

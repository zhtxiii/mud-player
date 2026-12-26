// help.c

#include "/doc/help.h"

inherit F_CLEAN_UP;

// 游戏里的帮助就是《玩家攻略》：doc/guide/ 下的文本由 bot/tools/help_build.py 从攻略的 Markdown 生成。
//   help                     攻略的目录（doc/guide/index）
//   help <章名> [节号]       整章，或者只看那一节（章名、编号、旧帮助的主题名都记在 doc/guide/topics）
//   help <指令>、<英文技能名>、<环境变量>   doc/guide/cmd/<主题>
// 攻略里没有的主题照原来的办法找：指令自带的说明、玩家自己的搜索路径、/doc/help 等旧说明。
#define GUIDE_DIR	"/doc/guide/"
#define ASCII_SET	"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-+"

string *default_search = DEFAULT_SEARCH_PATHS;

// 去掉行尾的 \r（文件是 LF 还是 CRLF 都能用）
string chop(string s)
{
	int i;

	if( (i = strsrch(s, "\r")) != -1 ) return s[0 .. i-1];
	return s;
}

// 全是数字，而且不超过两位：节的编号
int digits(string s)
{
	int i;

	if( !strlen(s) || strlen(s) > 2 ) return 0;
	for (i = 0; i < strlen(s); i++)
		if( strsrch("0123456789", s[i .. i]) == -1 ) return 0;
	return 1;
}

int ascii_only(string s)
{
	int i;

	for (i = 0; i < strlen(s); i++)
		if( strsrch(ASCII_SET, s[i .. i]) == -1 ) return 0;
	return 1;
}

// 攻略的 topics 表：主题<TAB>章<TAB>节（节是 - 表示整章）
mixed guide_topic(string topic)
{
	string *rows, *row;
	int i;

	rows = explode(read_file(GUIDE_DIR + "topics") || "", "\n");
	for (i = 0; i < sizeof(rows); i++) {
		row = explode(chop(rows[i]), "\t");
		if( sizeof(row) >= 3 && row[0] == topic ) return ({ row[1], row[2] });
	}
	return 0;
}

int main(object me, string arg)
{
	string file, topic, rest, text, ch, key, *search, *words;
	int i;
	object ob;
	mixed hit;

	// If no topic specified, give the table of contents of the guide.
	if( !arg ) {
		cat(GUIDE_DIR + "index");
		return 1;
	}

	seteuid(getuid());

	// 主题 [节号]
	words = explode(replace_string(arg, "　", " "), " ") - ({ "" });
	topic = sizeof(words) ? words[0] : "";
	rest = (sizeof(words) > 1 && digits(words[1])) ? words[1] : 0;
	key = (sizeof(words) == 1 && ascii_only(arg)) ? topic : arg;

	if( strlen(topic) && strlen(topic) <= 60 && strsrch(topic, "/") == -1 ) {
		if( ascii_only(topic) ) topic = lower_case(topic);

		// The old `help topics` is the table of contents too.
		if( topic == "topics" ) {
			cat(GUIDE_DIR + "index");
			return 1;
		}

		// 1. A chapter or a section of the guide.
		if( (hit = guide_topic(topic)) ) {
			ch = hit[0];
			if( rest && file_size(GUIDE_DIR + ch + "." + rest) <= 0 ) {
				write("攻略的这一章没有第 " + rest + " 节：打 help " + topic
					+ " 看整章，开头是这一章的目录。\n");
				return 1;
			}
			file = GUIDE_DIR + ch + (rest ? "." + rest : "");
			if( !stringp(text = read_file(file)) )
				return notify_fail("攻略的文件读不出来：" + file + "\n");
			me->start_more(text);
			return 1;
		}

		// 2. A command, a skill, an environment variable: doc/guide/cmd/<主题>
		if( file_size(GUIDE_DIR + "cmd/" + topic) > 0 ) {
			if( !stringp(text = read_file(GUIDE_DIR + "cmd/" + topic)) )
				return notify_fail("攻略的文件读不出来：" + GUIDE_DIR + "cmd/" + topic + "\n");
			write(text);
			// 指令自己的说明跟在后面（旧版）
			if( topic != "help" && stringp(file = me->find_command(topic))
			&&  objectp(ob = load_object(file)) && function_exists("help", ob) ) {
				write("\n── 这个指令原来的说明（旧版；和上面不一致的地方，以攻略为准）──────\n");
				return file->help(me);
			}
			return 1;
		}
	}

	// 3. Not in the guide: the old way.
	// Else, try if a command name is specified.
	if( stringp(file = me->find_command(key)) ) {
		if( objectp(ob = load_object(file)) && function_exists("help", ob) )
			return file->help(me);
		return notify_fail("有这个指令存在，但是并没有详细的说明文件。打 help 看《玩家攻略》的目录。\n");
	}

	// Search the individual search path first.
	if( pointerp(search = me->query("help_search_path")) ) {
		i = sizeof(search);
		while(i--) if( file_size(search[i] + key)>0 ) {
			me->start_more( read_file(search[i] + key) );
			return 1;
		}
	}

	// Support efun/lfun help with same name as other topics such as
	// ed() and ed command.
	sscanf(key, "%s()", key);

	// Finally, search the default search paths.
	if( pointerp(default_search) ) {
		i = sizeof(default_search);
		while(i--) if( file_size(default_search[i] + key)>0 ) {
			me->start_more( read_file(default_search[i] + key) );
			return 1;
		}
	}

	return notify_fail("没有针对这项主题的说明文件。\n"
		"游戏里的帮助就是《玩家攻略》：打 help 看目录；help <章名> [节号]、"
		"help <指令>、help <英文技能名>。\n");
}

int help(object me)
{
	write("指令格式：help                      《玩家攻略》的目录\n"
	      "          help <章名> [节号]        例：help 新手上路、help 6、help 战斗 5\n"
	      "          help <指令>              例：help kill\n"
	      "          help <英文技能名>        例：help fonxansword\n"
	      "\n"
	      "游戏里的帮助就是《玩家攻略》，看到“== 未完继续 N% ==”时回车翻页，q 退出，\n"
	      "b 回到前一页。原先帮助的主题名（newbie、combat……）现在给出的是攻略的章节。\n");
	return 1;
}


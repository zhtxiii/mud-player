inherit ROOM;

void create()
{
        set("short", "竹林6");
        set("long", @LONG
这是一座茂密的竹林。当你进入后彷佛迷失了方向！
LONG
        );
        set("exits", ([ /* sizeof() == 2 */
                "east" : __DIR__"bamboo",
                "north" : __DIR__"bamboo3",
        ]));
        set("outdoors", "latemoon");
        setup();
        replace_program(ROOM);
}

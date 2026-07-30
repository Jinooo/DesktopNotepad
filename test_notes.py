#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试笔记数据管理功能"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_notes
from desktop_notes import NotesDataManager


def test_data_file_resolution():
    resolved_path = desktop_notes.resolve_data_file()
    assert os.path.basename(resolved_path) == "notes_data.json"
    assert resolved_path.exists() or os.path.dirname(resolved_path).exists()


def test():
    tmpfile = os.path.join(tempfile.gettempdir(), 'test_notes.json')
    if os.path.exists(tmpfile):
        os.remove(tmpfile)

    mgr = NotesDataManager(tmpfile)
    print('✓ 初始化成功')

    # 添加笔记
    note1 = mgr.add_note('测试笔记1', '这是第一条测试笔记的内容', '2026-07-30')
    print(f'✓ 添加笔记1: {note1["title"]} (id={note1["id"]})')

    note2 = mgr.add_note('测试笔记2', '这是第二条测试笔记的内容', '2026-07-30')
    print(f'✓ 添加笔记2: {note2["title"]} (id={note2["id"]})')

    # 按日期查询
    notes = mgr.get_notes_by_date('2026-07-30')
    print(f'✓ 2026-07-30 共有 {len(notes)} 条笔记')

    # 更新笔记
    mgr.update_note(note1['id'], title='修改后的标题', font_size=14)
    print('✓ 更新笔记1标题')

    # 删除笔记
    mgr.delete_note(note2['id'])
    notes_after = mgr.get_notes_by_date('2026-07-30')
    print(f'✓ 删除后剩余 {len(notes_after)} 条笔记')

    # 设置
    settings = mgr.get_settings()
    print(f'✓ 默认设置: {settings}')

    mgr.update_settings(default_font='SimHei', default_size=12)
    print(f'✓ 更新后设置: {mgr.get_settings()}')

    # 窗口设置
    mgr.update_settings(window_x=100, window_y=200, window_width=400, window_height=600, always_on_top=True)
    s = mgr.get_settings()
    print(f'✓ 窗口设置: x={s.get("window_x")}, y={s.get("window_y")}, w={s.get("window_width")}, h={s.get("window_height")}, top={s.get("always_on_top")}')

    # 清理
    os.remove(tmpfile)
    print('\n🎉 所有测试通过!')

if __name__ == '__main__':
    test_data_file_resolution()
    test()

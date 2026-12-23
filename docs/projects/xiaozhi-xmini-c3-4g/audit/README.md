# audit/

门禁输出目录，不建议手工编辑：

- `reports/gates-<时间>.md` — 每次门禁报告
- `reports/gates-latest.json` — 机器可读的最新结果
- `reports/summary.md` — `hw report` 生成的交付摘要
- `manifests/release-manifest.json` — 发布清单（SHA256）

常用命令：

```bash
python ../../_aihw/bin/hw.py gates .
python ../../_aihw/bin/hw.py manifest .
python ../../_aihw/bin/hw.py report .
```

注意：`gates` 会用 `kicad-cli` 现场重跑 ERC/DRC/Gerber/钻孔，不读历史结论。
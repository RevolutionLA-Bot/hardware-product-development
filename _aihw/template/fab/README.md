# fab/

放制造包：

- `*Gerber*.zip`（含 Gerber + 钻孔）
- `*BOM*.csv`
- `*CPL*.csv` / `*Pick*.csv`
- 钻孔文件、贴片预览快照

放行条件：

- [ ] Gerber zip 与现场从当前 PCB 重导的文件名/内容一致（时间戳归一后）
- [ ] 钻孔数 = 交付包 = 现场导出
- [ ] BOM/CPL/PCB 位号集合一致
- [ ] 料号官网参数/库存核对；替代料焊盘核对
- [ ] 极性件方向、扩展库勾选
- [ ] 生成 `audit/manifests/release-manifest.json`
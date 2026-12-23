# 阶段 3：制造包

- [ ] Gerber 从当前 PCB 现场重导，与交付 zip 文件名/内容一致（时间戳归一）
- [ ] 钻孔数 = 交付包 = 现场导出
- [ ] BOM/CPL/PCB 位号集合一致
- [ ] CPL 坐标逐件；Y 符号与工具链交叉验证
- [ ] 每颗料 MPN/封装/参数/库存核对
- [ ] 替代料焊盘/极性核对
- [ ] 扩展库勾选；极性件方向
- [ ] 采购总表/下单清单指向当前版本
- [ ] 生成 `audit/manifests/release-manifest.json`
- [ ] 全工程 grep 旧版本 token

## 门禁
- [ ] `hw manifest` + `hw gates` 全过
- [ ] `release_gate.py` PASS

**放行**：制造包与当前设计逐字节/逐件一致；采购链完整。
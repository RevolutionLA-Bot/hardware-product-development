# firmware/

放固件工程与构建产物：

- 源码
- `sdkconfig.defaults`
- `build/*.bin`（门禁会记录大小与 SHA256）
- 烧录/测试说明

放行条件：

- [ ] 引脚映射与网表逐项一致
- [ ] `sdkconfig.defaults` / `sdkconfig` / `build/config/sdkconfig.h` 一致
- [ ] 从干净树可重建
- [ ] 深睡 hold、唤醒源、掉电完整性、SD 挂载顺序已检查
- [ ] 首件上电顺序写入测试记录
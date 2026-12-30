# 近地小行星发现统计 · 微信小程序

[统计网页](https://rbliu.github.io/nea/) · [小程序构建记录](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-wechat.yml) · [月度更新记录](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-monthly.yml)

## 试用

1. 在 GitHub Actions 选择一次成功的小程序构建，下载 Artifacts 下的 `NEA-WeChat-YYYY-MM`。解压后，使用[微信开发者工具](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)导入含 `project.config.json` 的目录。
2. 工程默认使用 `touristappid` 占位。可在开发者工具中使用测试号或选择自己的小程序 AppID。体验版、真机预览和正式提审需要相应的微信账号权限。请使用独立的解压目录调试，避免工具在构建目录内写入个人配置。
3. 检查年月、累计模式、刻度、中英文、展开台站、分享卡片、查看长图和 CSV 发送。长图打开微信图片预览，可按需长按保存。默认使用北京时间上一个完整月，内置快照较旧时标明最新可用月份。分享链接携带原年月、范围、语言和刻度。

## 每月更新

只使用已有的 NEA 定时任务。每月 1 日北京时间 11:23 触发，完成 MPC 三表校验、SQLite 对账和网站数据发布步骤后，调用小程序构建流程。构建检出本轮实际提交的版本，读取 `nea/data.json` 并校验 `_nea/rules.json` 的版本，生成 `miniprogram/catalog.js`。小程序运行时从本地读取，不请求 GitHub，不使用云开发。统计定义见[项目说明](../README.md)。

推送小程序代码到 master 只做构建和测试。也可单独选择 **NEA WeChat Mini Program → Run workflow** 在 master 上重试，不重新下载 MPC 数据。构建成功后保留 60 天的工程包。小程序失败不回滚已更新的网站。启用上传后，若数据未覆盖上一个完整月，上传会停止，旧数据不会被包装成新月份。

## 首次启用微信开发版上传

1. 准备小程序账号和 AppID。在[微信公众平台](https://mp.weixin.qq.com/)完成主体、类目与备案等平台要求。管理员在「开发管理 → 开发设置 → 小程序代码上传」生成[代码上传密钥](https://developers.weixin.qq.com/miniprogram/dev/devtools/ci.html)。请勿使用 AppSecret 替代。
2. 在 GitHub 仓库 [Actions Variables](https://github.com/rbliu/rbliu.github.io/settings/variables/actions) 添加仓库变量 `WECHAT_APPID`。在 [Actions Secrets](https://github.com/rbliu/rbliu.github.io/settings/secrets/actions) 添加仓库机密 `WECHAT_UPLOAD_KEY`，内容为上传密钥文件的完整多行原文，包括首尾行。密钥仅在上传步骤传给微信工具，不要把密钥提交到代码库、粘贴到聊天或写入配置文件。
3. 微信若已启用上传 IP 白名单，执行上传的机器必须具备获准的出口 IP。GitHub 托管的普通运行器不保证固定出口。可在有固定出口的受信任运行器上运行上传流程，或用下载的工程在已获准的本地开发者工具中上传。请勿为此放开大段 IP 范围。
4. 首次先在[手动构建](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-wechat.yml)勾选 `upload`，确认微信后台出现对应开发版并试用。成功后添加仓库变量 `NEA_WECHAT_UPLOAD`，值为 `true`，即可开启按月上传。设为 `false` 或移除此变量即退回只打包模式。未配置开关时不会发起月度微信上传。
5. 上传后由管理员在微信「小程序助手」核对版本号及截止月份，提交审核，通过后再发布。若客户端无相关入口或需要补充材料，改用[微信公众平台版本管理](https://developers.weixin.qq.com/miniprogram/dev/framework/quickstart/release.html)。审核未通过或未发布时，用户仍看到上一版的内置数据。

## 本地构建和验证

在本目录使用 Node.js 22 及以上版本运行。只生成工程包可直接运行 `node build.js`，不依赖 npm 或微信凭据。日常编辑在 `src` 中完成，`dist` 为生成目录，不提交。

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
node compile.js
```

测试覆盖统计总数、每个自然月及两种区间、同名次、单列记录、分类与台站、北京时间跨年、年份边界、分享参数和离线导出。另用微信 WXML/WXSS 编译器和 miniprogram-ci 默认项目限制执行离线编译。此步骤不使用上传凭据。真机行为和微信服务器校验仍须在实际账号下确认。

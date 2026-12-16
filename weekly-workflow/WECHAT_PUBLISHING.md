# 微信公众号图片上传与草稿发布

## 本机已跑通的链路（2026-09-14；2026-12-14 更新排版与发布前模板）

- **公众号排版规范（参考 ParaDaily 极简杂志风，去 AI 味）**：
  - 严禁给品牌名/实体词自动喷青绿色高亮（`#147D86` 等），全篇采用克制黑白灰杂志排版；
  - 正文：`PingFangSC-Light` `16px`、`line-height: 1.95em`、`letter-spacing: 0.034em`、`color: #202020`、`font-weight: 300`、`text-align: justify`；
  - 强调加粗：纯墨黑 `#111111`、`font-weight: 600`；
  - 章节标题：顶部分隔细线 `1px solid #E8E8E8` + `19px` 墨黑标题；小节标题：`16px` 墨黑 + 左侧 `2px solid #202020` 细竖线；
  - 引用/导读块：极简浅灰底 `#F8F8F8` + 左侧 `2px solid #202020`；
  - 图片：不加「本章关系的概念表达 / AI生成概念图」等无信息增量的套话图注（仅保留 `alt`）；文首日期行附带「预计阅读时间」。
- **每次发布前自动配齐模板（`wechat-output/templates/tanwei-prepublish.json`）**：
  - 顶部自动插入探微观智头图 Banner；
  - 摘要末尾自动附带日期区间后缀（如 `（12.7-12.13）`），作者默认 `Jialu`；
  - 文末自动拼接完整发布尾块（分隔线 + 扫码加入社群卡片 + 关于我们探微观智 + 阅读往期热文列表）。
- 优先阅读 `AI_Blog/docs/wechat-draft-agent-guide.md`，执行最新版 `AI_Blog/scripts/wechat-publish.mjs`。
- 本机凭据存于 macOS 钥匙串，服务名为 `codex.wechat.app-id` 和 `codex.wechat.app-secret`；环境变量为空不代表未配置。只读入进程内存，不输出值。
- 已内联排版的周报使用 `--preserve-inline-styles`，正文 data 图片先转换为已核验的本地路径；获取凭据后检查重复草稿，创建成功必须回查。
- 本次可参考 `reports/2026-09-13-ai-weekly/send_wechat.mjs` 和同目录 `wechat-draft-receipt.json`。只发送草稿，不正式发布。

脚本：`tools/wechat-publish.mjs`

它会扫描 HTML 中的本地图片，上传到微信公众号正文图片接口，将 `src` 替换成微信 CDN 地址，并输出一份可以直接复制的 `*-wechat-ready.html`。可选地，它还能上传封面并调用草稿箱接口创建草稿。

## 1. 先检查，不上传

```bash
node tools/wechat-publish.mjs \
  --input wechat-output/ai-native-sdlc-wechat.html
```

默认是 dry-run：不读取凭据、不联网、不写入微信。它会列出图片数量、缺失文件和需要压缩的图片。

## 2. 在本机配置公众号凭据

不要把密钥写进脚本或聊天记录。在当前终端中设置：

```bash
export WECHAT_APP_ID='你的公众号 AppID'
export WECHAT_APP_SECRET='你的公众号 AppSecret'
export WECHAT_AUTHOR='可选的默认作者名'
```

也可以只设置已有的短期凭据：

```bash
export WECHAT_ACCESS_TOKEN='已有 access_token'
```

公众号需要具备素材与草稿箱 API 权限，并在微信公众平台完成相应的服务器 IP 白名单配置。

## 3. 上传图片，生成可复制 HTML

```bash
node tools/wechat-publish.mjs \
  --input wechat-output/ai-native-sdlc-wechat.html \
  --execute
```

默认输出：

```text
wechat-output/ai-native-sdlc-wechat-wechat-ready.html
```

该文件中的本地图片地址已经替换为微信返回的 CDN 地址。打开后复制正文，微信公众号编辑器就能直接接收图片。

超过正文图片接口限制的 PNG 会在临时目录中转成较小的 JPEG 再上传，项目里的原图不会被修改。

## 4. 直接创建公众号草稿

脚本会默认读取 HTML 的 `og:image` 作为封面，压缩后上传为缩略图素材：

```bash
node tools/wechat-publish.mjs \
  --input wechat-output/ai-native-sdlc-wechat.html \
  --execute \
  --create-draft \
  --source-url 'https://bytedance.larkoffice.com/docx/ZgMfd3xGvoiZqEx70vmc9MTQnte'
```

也可以使用已有封面素材：

```bash
node tools/wechat-publish.mjs \
  --input wechat-output/ai-native-sdlc-wechat.html \
  --execute \
  --create-draft \
  --thumb-media-id '已有的微信 thumb media_id'
```

创建成功后，终端会显示草稿的 `media_id`。草稿可在微信公众平台后台继续检查和编辑。

## 缓存与重复执行

上传结果默认保存在 HTML 同目录下的：

```text
wechat-output/.wechat-media-cache.json
```

缓存以图片 SHA-256 为键。同一张图片再次出现时会复用原来的微信地址，避免重复上传。需要强制重传时添加 `--refresh`。

## 常用参数

| 参数 | 用途 |
| --- | --- |
| `--output <path>` | 指定可复制 HTML 的输出路径 |
| `--title <text>` | 覆盖草稿标题 |
| `--author <text>` | 覆盖作者名 |
| `--digest <text>` | 覆盖摘要 |
| `--thumb-file <path>` | 指定本地封面图片 |
| `--thumb-media-id <id>` | 复用已有微信封面素材 |
| `--refresh` | 忽略缓存并重新上传 |
| `--no-optimize` | 图片超限时直接报错，不自动压缩 |
| `--keep-dot-labels` | 草稿中保留展开的 HTML 点阵标签，默认会压缩为等宽文字以控制草稿体积 |

## 安全约束

- 没有 `--execute` 时绝不会调用微信接口。
- 日志不输出 AppSecret、access token 或完整接口 URL。
- 凭据只从当前进程环境变量读取。
- 创建草稿不会自动发布或群发，最终发布仍需在公众号后台确认。

官方接口参考：

- [上传图文消息正文图片](https://developers.weixin.qq.com/doc/offiaccount/Asset_Management/Adding_Permanent_Assets.html)
- [新增草稿](https://developers.weixin.qq.com/doc/offiaccount/Draft_Box/Add_draft.html)

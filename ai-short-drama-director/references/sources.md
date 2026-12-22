# 参考资料、出处与证据等级

这是独立编写的导演方法与检验工具；不是第三方技能拼接包。不执行这些仓库的代码，不复制案例提示词、图像和演出内容。研究范围为截至 2026-12-23 读取的下列项目文档和部分公开案例说明。未来遇到模型版本或节点支持变化，按可访问的最新官方文档核实；不要拿旧社区经验冒充模型文档。这里的实验是作者报告，不代表本 Skill 已进行实机复现。

| 来源（点击可读） | 提炼的能力 | 证据/限制 |
|---|---|---|
| [Awesome Short Drama Skills](https://github.com/UnderleveledBuilder/awesome-short-drama-skills) | 导航和分类 | 收录并非全项目实测 |
| [MiniMax H3 官方 prompt writing](https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing) · [base-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt) · [ref-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt) | 输入模式、英文格式、标签、时间码、声画 | 官方格式约束，不等于实际输出精确服从 |
| [T8 Creative DNA](https://github.com/T8mars/minimax-h3-prompt-skill-T8) · [近脸退为人景全景](https://github.com/T8mars/minimax-h3-prompt-skill-T8/blob/main/catalog/cases/x-antonioleivag-2087290562781081994-browser-2087290562781081994-video-1/SUMMARY.md) · [微缩逃亡](https://github.com/T8mars/minimax-h3-prompt-skill-T8/blob/main/catalog/cases/x-futurevibesai-2086777152666796255-browser-2086777152666796255-video-1/SUMMARY.md) · [紧张遭遇结构](https://github.com/T8mars/minimax-h3-prompt-skill-T8/tree/main/skills/stage-startle-to-truce-encounter) | 从案例提取空间反转、持续动作线、可见结果、随镜头改变视觉主导权；不同镜头承担不同信息 | 看过案例文本与模板说明、H3 英文示例，不声称逐帧解码其全部视频；仅借用机制 |
| [H3 Storyboard](https://github.com/phileiny/h3-storyboard-skill/blob/main/skills/h3-storyboard/SKILL.md) · [实验及证据分级](https://github.com/phileiny/h3-storyboard-skill/blob/main/skills/h3-storyboard/SOURCES.md) | 先目的后构图、表演节拍控制、换角度的可见结果、对白挤占、用剪辑修复 | 作者的部分同 seed 控制实验，样本少、项目水平。PSNR只能表征变化，不能独立证明表演正确 |
| [Visual Skills：dramat​urgy](https://github.com/smixs/visual-skills/blob/main/video/references/dramaturgy.md) | 戏剧功能、调度、镜头运动动机、物理细节、节奏 | 通用电影方法，不直接采用 Seedance 语法。作者资料 CC BY 4.0；此处原创归纳并注明出处 |
| [Forest Laoli H3：导演前置决策](https://github.com/lixiaoxiao9888-create/forest-laoli-h3/blob/main/forest-laoli-h3/references/h3-director-mindset.md) · [空间状态](https://github.com/lixiaoxiao9888-create/forest-laoli-h3/blob/main/forest-laoli-h3/references/spatial-anchor-and-hold.md) | 连续性账本、可变道具、跨段锚与资源分离，预检思路 | 经验和 lint 自述；不采用未验证的米数、词根绝对禁令、固定镜头人数、固定物理上限或 480p 必可用断言 |
| [Fight Prompt Director](https://github.com/irenerachel/fight-prompt-director/blob/main/SKILL.md) · [场面因果设计](https://github.com/irenerachel/fight-prompt-director/blob/main/references/fight-design.md) | 目标、动作差异、起动→接触/反应→空间后果，速度和紧张程度独立 | 动作编排框架，未证实固定招式数或超短切点对所有 H3 版本可行 |
| [Acheng Director](https://github.com/AharaOoO/acheng-director-skill) · [分镜与运镜规范](https://github.com/AharaOoO/acheng-director-skill/blob/main/references/20-storyboard-compiler.md) · [动作编排](https://github.com/AharaOoO/acheng-director-skill/blob/main/references/40-action-choreography.md) | 真实机身路径、运动白模索引作为导演参考、轴线/视差、动作接触→反冲→下一拍 | 阅读文档和索引，不声称看过所有白模视频，不把内部编号/数值器材参数直接塞模型；未用当前 H3 工作流实测 |

用户提供的优秀提示词案例与自身项目 V4 文字修订：提炼中文自然段格式、动作触发运镜、连续终态和原参考身份保留。案例文本的满意反馈只证明用户认可表达方式，不是 MiniMax H3 实测结果；不将个人项目正文和附件纳入公开通用 Skill。

## 冲突处理

1. 官方格式优先；中文完整版必须保留，英文投喂按官方格式原样保留字段/标签。绝不以英文版代替中文说明，亦不宣称中文一定同样有效。
2. 用户明确偏好优先：不写数值焦距。源资料内有镜头毫米、固定景深比例等示例，均不进入本 Skill 的分镜/提示词。
3. H3 官方建议细节丰富，而社区有保守镜行长度规则。取有用信息密度、时长和可见性，不强制字符数或堆形容词。
4. 微表情的单拍策略非全身动作的硬上限；动作戏可以多阶段但要检验接触清晰度和剪辑。社区存在正反证时，先做小规模对照而非宣布模型做不到。
5. 参考素材决定模型能看到的内容；通过空间与状态管理提高一致性的机会，不保证精确几何、时序、身份或音色。新证据应从授权的实际工作流测试中获取。

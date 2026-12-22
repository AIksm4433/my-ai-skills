# H3 投喂编译：中文完整导演稿 ⇄ 英文官方结构

官方来源：[MiniMax H3 prompt writing](https://github.com/MiniMax-AI/MiniMax-H3/tree/main/skills/h3-prompt-writing)，尤其 references/base-en.txt 和 ref-en.txt。首先确认实际 ComfyUI checkpoint、参考输入口和帧/时长设置；如果用户的工作流需要特殊字段或已有提示词增强器，不重复加增强标记。默认按官方 4–15 秒；超出仅经节点能力验证。不要承诺性能。

## 1. 选实际生成模式

| 条件 | 模式 | 正文格式 |
|---|---|---|
| 不挂任何参考 | T2VA | 3 字段 |
| 真正首帧为一张图 | I2VA | 首帧对齐行 + 3 字段 |
| 首尾关键帧 | FL2VA | 两图对齐行 + 3 字段 |
| 只有结尾关键帧 | L2VA | 尾帧对齐行 + 3 字段 |
| 角色/场景/道具图、多模态参考用于生成 | Ref2VA | 6 字段 |

不要用角色白底图直接当首帧。如果没图，用 T2VA 或明确待图的 Ref2VA 计划；若用户计划自行生图，附件列为 planned。参考图不是必然要每镜都生首帧。模型/节点限制由实际文档/工作流决定，别把其他 H3 变体、第三方机检阈值硬当官方限制。高级视频编辑/延续/音频复用需核查当前官方 ref-en 指南和用户工作流。

## 2. 中文主稿

每段明确生成时长、画幅（在参数表，不必硬塞正文）、模型/模式、参考素材和时序。中文导演稿完整表达模型可见行为，而非单独写一句概要或几条关键词。中文主稿版式为「景别 / 拍摄角度 / 运镜及提示词」，正文按画面发生顺序把摄影机的实际路径与人物动作融为连续描述（见 [真实机位与运镜路径](camera-motion.md)）。中文提示词至少具备与英文每镜相同的具体信息（顺序、相对位置、事件、光影、声音、动作、构图、台词与结尾），每镜时间码对应。H3 英文稿独立复制文件，不混入中文解释；仅原语言对白/歌词和确需生成的可见文字保留。中文工作流可用中文稿试跑，但不冒称符合官方英文格式。不能仅英文而没有中文。

## 3. 三字段 Base

按官方顺序，每字段一段，第一镜 [Shot 1] 不加时间。后续镜从 [Shot 2] At 00:03.500, the camera cuts to ... 开始（时间码是段内切点，后续必须递增且小于本段时长）。同镜动作连贯写，不添加假切点。开头描述统一画风和第一格。

T2VA 无对齐行。I2VA 在第一行写：
    For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.

FL2VA 在第一行写：
    How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from [Shot N]) aligns with the S.SS-second mark of the target video.

L2VA 在第一行写：
    How the reference pictures align with the target video — <Picture 1> (from [Shot N]) aligns with the S.SS-second mark of the target video.

将 N 替换为最终镜头号，S.SS 替换为目标时长（两位小数），对齐行后空行。FL2VA 优先单镜连续过渡，用户/素材要求切镜时才切。写明从首帧开始如何可见变化并自然落到末帧。

    integrated_multimodal_description: [Shot 1] [可见画面，英文正文]
    [Shot 2] At 00:03.500, [硬切到与中文相同的下一镜]
    overall_soundscape: [1–4句，环境、动作与非语言声]
    non_diegetic_music: [1–3句，配器/节奏/动态；无音乐 N/A]

## 4. 六字段 Ref2VA

顺序如下。示意非完整投喂样例，替换全部括号说明；实际英文正文不留占位符。

    subject_definitions:
    <Subject 1> is ... in <Picture 1>.
    <Subject 2> is ... in <Picture 2>.
    summary:
    [reference generation] ...
    retention_analysis:
    <Subject 1> (appears in [Shot 1], [Shot 2]): fully_preserved - ...
    <Subject 2> (appears in [Shot 2]): fully_preserved - ...
    detailed_description:
    [统一画风英文说明1–2句，官方允许置于第一镜前]
    [Shot 1] ...
    [Shot 2] At 00:03.500, the camera cuts to ...
    overall_soundscape:
    ...
    non_diegetic_music:
    ...

- <Subject N> 指参考素材提供的视觉内容（人、物、场景、效果、姿势等），图像仅用于定义主体时直接在定义中引用 <Picture N>，无需把这张图另列为独立主体。多个素材可定义同一主体。
- 实际关键帧、构图或分镜锚点用独立 <Picture N> 定义。视频用于结构、延续、编辑时用 <Video N>；音频实际启用时用 <Audio N>。各类别编号独立，不能根据视频和音频编号推断是否同源。
- summary 从方括号任务类型起始（普通多参考生成 [reference generation]）；实际关键帧可为 [keyframe completion + reference generation]。只写实际关系，引用已定义主体。保留关系逐项记录实际出场镜与锁定范围。视觉关系 fully_preserved、partially_preserved、attribute_transfer、weak_reference；音频关系 fully_copy、partially_copy、reference、weak_reference。对会变化的部分描述允许变化，不同时要求门永远关闭又开门。新动作本身不等于身份丢失；按定义的角色范围决定。
- 在实际出现的镜头中使用已定义主体标签。初次清晰出现写相关身份锚、位置、动作；后面可简写但保留易漂移特征。不要在画内描述声源的画外动作或编造填充角色。镜头自然语言表达实际起止机位、主要路径、速度、追踪主体和可见构图变化；区分原地横摇、机身横移和硬切；保留中文动作支点、接触、受力、反应和下一拍，不将它们压缩成泛化形容词。**不写数值焦距**。

## 5. 对白、声音和时长

- 实际发声者首次出场分配 (S1)、(S2)……，同一段内保持稳定；项目保留全局角色/声线映射。人类发声可见时写 <Subject 2> (S1) ... says: <d>[Chinese] 原台词。</d>。纯文本主体用稳定身份描述。无声角色不加 S 标签。
- 画外内心声：用 says in an off-screen voiceover: <d>[Chinese] ...</d>，对应可见角色嘴唇自然闭合（非人类按其解剖描述嘴部），声明应紧邻对白。纯画外旁白无可见对应角色，不虚构一张脸。对白内容与原台词核对；不加引号外的口播指令，不用无意义补句。若跨镜同一句，按官方用 <scenetrans> 标连续；剪掉未说完用 <cutoff> 仅限原剧情要求。
- 以实际 TTS/演员语速为准；缺音频先按自然普通话约 3–5 汉字/秒估算，再留呼吸和动作空间。长对白分成自然语义镜/段或另做画外音轨，不机械加倍语速。社区对照表明声音可能挤占邻镜时间；对白与高风险连续性可分别生成再剪。
- 同步声在发生的镜中对应行为，如碎壳声、木板颤动、鞋底摩擦，整体声景汇总环境、物理动作和非语言声；说话已经放在时间轴，不在声景里重抄对白。配乐明确器乐/节奏/强弱、无音乐写 N/A。整体声景仅在明确全静音时写 N/A。
- 默认干净底片，字幕、水印、复杂 UI、精确文字后期处理；按用户要求保留实际需出现的文字（英文双引号内保留原文）。主要用正向可见约束替代大量否定词。无字幕可明确 clean subtitle-free picture，避免反复提禁止词触发意外图层。
- 单镜信息密度和细节由动作复杂度、时长决定；英文官方建议全段细节充分，不强制每镜词数/数值焦距。删同义反复与镜外不可见信息，不删因果、起始、运动、镜末状态；较复杂的全段可达到数百英文词，短动作则短。先做样段试片，别用词数冒充成功。

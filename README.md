# 多格骨牌的素因子最大值

给定面积 `n`，同一个 `n` 格轮廓最多能被多少种不同的素拼块分别铺满？记这个最大值为 **M(n)**。这里的“分别”是指每次铺满只使用一种拼块的全等副本；同一拼块有多种铺法，仍只算一个因子。

本仓库提供证明、求值程序、铺法证书及用于复算的独立实现。这里的“独立”指程序使用不同计算方法，不指已经通过外部同行评议。

## 结果与范围

- **任意面积的精确求值。** [搜索算法与最优性证明](任意面积-通解与证明.txt)给出一个必定终止的精确算法，并能返回最优轮廓。[另一份代数证明](任意面积-常数项公式与证明.txt)将答案写成一个显式多项式的次数。这两种方法都不保证大面积时计算很快。
- **何时恰为 1。** 对所有 `n ≥ 2`，`M(n) = 1` 当且仅当 `n` 为素数或等于 4、9。对其余面积，证明给出同一轮廓至少两种素因子的构造，但不意味着最大值就是 2。见[分类定理与证明](素因子唯一-分类定理与证明.txt)。
- **四个具体最大值。** `M(14) = 10`、`M(15) = 3`、`M(16) = 12`、`M(17) = 1`。14～16 格既有可达例子，也有排除更大值的穷尽性论证；17 格由素数面积直接得到。见[审计结果](hamilton-audit.json)和[复算代码](audit_hamilton.py)。

下图给出了面积 25 的一个具体下界：两幅图的外轮廓完全相同，只有红点格改变了归属。左图使用五格直条，右图使用另一种五格素拼块。**这证明 M(25) ≥ 2，不是 M(25) = 2。**

![同一个 25 格轮廓的两份完整铺法，标点格在两种铺法间改变归属](25格-双铺法.png)

## 问题出处及数表差异

研究对象来自 Gordon Hamilton 的 [OEIS A380455](https://oeis.org/A380455)。我们按条目所引的 [A342430](https://oeis.org/A342430) 定义素性，采用共边连通、允许有洞、旋转与镜像视为全等的自由多格骨牌。单格是单位而非素拼块，补定义 `M(1) = 0`。

在此定义下，本仓库得到 `M(8) = 2`、`M(12) = 4`，而所核对的 [A380455 原始条目](https://raw.githubusercontent.com/oeis/oeisdata/main/seq/A380/A380455.seq)分别列为 4、5。例如，8 格轮廓的非平凡真素因子只可能是多米诺和 T 形四格块。我们的结果不代表 OEIS 已订正或认可本研究。

另有较早的[同题 Lean 证明记录](https://lefttosolve.com/c/oeis-a380455/simondev-yt-bot)，该记录注明与原题的一致性及新颖性仍待审查。本仓库不以该记录作为证明，也不主张世界首解。

## 怎样复算

用 **Python 3.10 或更新版本**，在仓库根目录运行；证明复算只依赖标准库，**不要使用 `-O`**。

```bash
# 全部测试
python -B -m unittest -v test_factor_polynomial test_level_one test_general test_research

# 直接计算四个最大值，然后用不同方法重做有限审计
python -B general_solver.py 14 15 16 17
python -B audit_hamilton.py

# 用常数项公式在小面积独立计算
python -B factor_polynomial.py 6 8 10

# 导出一个 25 格轮廓的两套逐格证书
python -B level_one.py 25 --cert witness-25.json
```

[复算入口](成果与复算入口.txt)列有更完整的命令；[计算结果与逐格证书](exact-results.json)包含面积 1～23 及 1009 的结果。生成演示用 PNG 才需要额外安装 Pillow；核验数学结果不需要它。

## English summary

For an edge-connected free polyomino with `n` cells (holes allowed), count the distinct prime tiles that can each tile the whole region on their own. We study the maximum of this count, `M(n)`. The repository supplies an exact algorithm, a constant-term formula, and a constructive proof that for `n ≥ 2`, `M(n) = 1` exactly at primes, 4, and 9. It also includes reproducible upper bounds and witnesses for the numerical cases above. These are research materials, not a claim of priority or peer-reviewed publication.

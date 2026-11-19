# 연도별 국내 ETF 순자산 추이 (예시 값). render_charts.py가 OUT을 주입한다.
import matplotlib.pyplot as plt

years = [2002, 2006, 2010, 2014, 2018, 2022, 2024]
assets = [0.3, 1.5, 6.1, 19.8, 41.0, 78.5, 173.0]

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(years, assets, marker="o", color="#2B6CB0")
ax.set_title("연도별 국내 ETF 순자산 추이 (예시)")
ax.set_xlabel("연도")
ax.set_ylabel("순자산 (조 원)")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT)  # noqa: F821

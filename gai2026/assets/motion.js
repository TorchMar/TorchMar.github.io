// 实验数据首次进入视口时播放一次。没有脚本时直接显示最终结果。
if ("IntersectionObserver" in window && matchMedia("(prefers-reduced-motion: no-preference)").matches) {
  const threshold = 0.2;
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio < threshold) continue;
      entry.target.classList.remove("is-waiting");
      observer.unobserve(entry.target);
    }
  }, { threshold });

  document.querySelectorAll(".metric-display, .bar-chart").forEach(element => {
    element.classList.add("is-waiting");
    observer.observe(element);
  });
}

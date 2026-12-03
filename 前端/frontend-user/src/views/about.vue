<template>
  <div class="about-page">
    <div class="card hero">
      <h2 class="title">关于本站</h2>
      <p class="intro">
        本站聚焦“音乐发现与分享”，提供歌曲与专辑浏览、搜索、个性化推荐与音乐社区等功能，旨在帮助乐迷发现好声音、记录播放、交流同频感受。
      </p>
    </div>

    <div class="card section-card">
      <h3 class="section">关于音乐的灵感</h3>
      <div class="quotes-grid">
        <figure class="quote-card">
          <blockquote>音乐，比一切智慧和哲学都更高。</blockquote>
          <figcaption>贝多芬</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>当言语停止，音乐开始。</blockquote>
          <figcaption>海涅</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>一首歌，就是一段被旋律收藏的记忆。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>节奏是城市的脉搏，旋律是心跳的回声。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>音乐可以改变世界，因为它可以改变人。</blockquote>
          <figcaption>博诺</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>好的旋律，总能让人重启一次心情。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>把生活调到你喜欢的音量。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>节奏不是速度，而是态度。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>听歌，是和过去的自己和解的一种方式。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>音符是情绪的形状。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>每个人都有一首循环不止的歌。</blockquote>
          <figcaption>匿名</figcaption>
        </figure>
        <figure class="quote-card">
          <blockquote>如果没有音乐，生命就是一场错误。</blockquote>
          <figcaption>尼采</figcaption>
        </figure>
      </div>
    </div>

    <div class="card section-card">
      <h3 class="section">使用说明</h3>
      <ol class="guide">
        <li>未登录用户可浏览首页、音乐库与社区内容。</li>
        <li>登录后可收藏音乐、发布与回复帖子，并获得更好的个性化推荐。</li>
        <li>顶部搜索支持按歌曲、专辑或音乐人快速检索目标音乐。</li>
      </ol>
      <div class="note">本站不收集与用途无关的个人信息，所有数据处理仅为提供音乐推荐服务。</div>
    </div>
  </div>
  
</template>

<script setup>
// 静态说明页，无需脚本逻辑
</script>

<style scoped>
.about-page { display: grid; gap: 16px; }
.hero { padding: 20px 24px; background: radial-gradient(420px 220px at 18% 10%, rgba(16, 192, 181, 0.12), transparent 60%); }
.section-card { padding: 18px 20px; }
.intro { color: var(--theme-text); line-height: 1.8; margin: 6px 0 2px; }
.section { margin: 6px 0 12px; font-weight: 800; }
.guide { margin: 0; padding-left: 18px; line-height: 1.9; }
.note { margin-top: 14px; color: var(--theme-muted); }

.quotes-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
@media (min-width: 780px) { .quotes-grid { grid-template-columns: 1fr 1fr; } }

.quote-card { margin: 0; padding: 12px 14px; border-radius: 12px; background: rgba(255, 255, 255, 0.03); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.06); }
.quote-card blockquote { margin: 0; color: var(--theme-text); line-height: 1.8; font-size: 15px; font-family: "Sora", "Space Grotesk", "Segoe UI", system-ui, sans-serif; position: relative; padding-left: 12px; }
.quote-card blockquote::before { content: ''; position: absolute; left: 0; top: 4px; bottom: 4px; width: 3px; border-radius: 2px; background: linear-gradient(180deg, var(--theme-primary), var(--theme-accent)); }
.quote-card figcaption { margin-top: 8px; color: var(--theme-muted); text-align: right; font-size: 13px; }
</style>

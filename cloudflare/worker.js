// 主な時計役。30分ごとに起動し、投稿の時間帯だけGitHub Actionsを動かす。
// 必要な設定: GITHUB_TOKEN（シークレット。対象リポジトリのActions書き込み権限のみ）、GITHUB_REPO（例 owner/repo）
export const ACTIVE_HOURS_JST = [7, 8, 9, 10, 12, 13, 14, 15, 21, 22, 23];

export function isActive(ms) {
  return ACTIVE_HOURS_JST.includes(new Date(ms + 9 * 3600 * 1000).getUTCHours());
}

export default {
  async scheduled(event, env) {
    if (!isActive(event.scheduledTime)) return;
    const res = await fetch(
      `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/post.yml/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_TOKEN}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "post-clock",
        },
        body: JSON.stringify({ ref: "main" }),
      },
    );
    if (!res.ok) throw new Error(`GitHubの起動に失敗: ${res.status}`);
  },
};

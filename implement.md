# 执行手册

1. 阅读 [规格](spec.md)、[计划](plans.md)和[记录](documentation.md)。在仓库根目录运行 `git status -sb`、`git log -3 --oneline` 与 `git remote -v`。按维护者本机约定核对远端。开始前保留未提交工作，远端领先时仅快进同步。
2. 使用 Blender 5.3.1。下文 `blender` 代表可执行文件。macOS 可直接使用应用包内的可执行文件，详见 [README](README.md)。本项目无需插件或网络。单独启动后台进程，避免影响已打开的窗口。
3. 运行下方构建与渲染。生成器使用固定随机种子。不同平台和去噪器的像素可能不同。检查几何、分组和画面，避免以像素哈希判断跨设备一致性。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build.py
blender -b build/Starship-V2.blend -f 1
```

4. 将每一阶段的实际命令、观察和恢复点写入项目记录。检查 `git diff --cached --check` 和暂存清单。提交前核对 `git var GIT_AUTHOR_IDENT` 与 `git var GIT_COMMITTER_IDENT`。遵守当前机器的提交身份和 GitHub 路由约定。
5. 推送该阶段到已授权的远端分支。取 `git rev-parse HEAD` 和 `git ls-remote origin refs/heads/main` 的首列做比较，确认一致。网络错误与验证失败需如实记录，恢复后重试。阶段提交可用 `git log --oneline -- documentation.md` 回查。

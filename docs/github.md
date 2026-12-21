# 学会把一次改动传到 GitHub

如果你已经有这个项目，先不要新建同名仓库。打开项目文件夹，在文件资源管理器地址栏输入 `powershell` 并按回车。

## 1. 看看本地和远程的关系

```powershell
git status -sb
git remote -v
git log --oneline -5
```

- Git 在本机记录代码的历史版本，GitHub 保存你推送上去的版本。
- `main` 是当前主分支，`origin` 是远程仓库在本地的简称。
- `git status` 看哪些文件变了，`git log` 看以前的版本。`git remote -v` 显示推送目标。

如果你是从别人的仓库下载来练习，请先在 GitHub 页面点 Fork，再克隆你自己账号下的副本。只有仓库所有者或获得写入权限的人才能直接更新原仓库。

## 2. 做一个属于自己的改动

在 `lessons/04_rag.py` 的 `docs` 列表中添加一条虚构的制度，例如「图书角每周三下午开放」。保存后运行下面的命令，问「图书角什么时候开？」。

```powershell
.\.venv\Scripts\python.exe -X utf8 lessons\04_rag.py
git diff -- lessons/04_rag.py
```

看到新增的那行前面带 `+`，说明 Git 发现了修改。在这个阶段，GitHub 还没改变。若终端停在分页画面，按 `q` 退出。

## 3. 选文件，检查，保存版本

```powershell
git add -- lessons/04_rag.py
git diff --cached --stat
git diff --cached
git commit -m "增加图书角开放时间的检索练习"
```

`add` 选择本次要保存的内容，`diff --cached` 检查选中了什么，`commit` 把选中的修改存成一个本地版本。如果提示没有改动，先检查文件是否已经保存。

公开仓库中任何人都能看到推送的内容，包括提交历史。检查文件名和具体改动，避免包含密钥、公司原文、账号信息、日志、截图中的个人信息或向量库。项目已在 `.gitignore` 排除常见数据文件和环境目录，该规则不能保护已经被 Git 跟踪的文件。

## 4. 推送并验证

```powershell
git push
git status -sb
gh repo view --web
```

`push` 把本地提交传到 GitHub。打开仓库后，确认页面上出现刚写的提交说明和文件内容。若远端有更新导致推送被拒绝，先用 `git fetch origin` 和 `git log --oneline --left-right HEAD...origin/main` 看差异。不要为了消除报错而强推。

## 附录 · 下次自己创建一个全新仓库

下面只用于**另一个新的项目目录**。先放好 `README.md` 和 `.gitignore`，确认 `git --version` 与 `gh --version` 可用。用 `gh auth status` 检查账号，没登录时再运行 `gh auth login`，按提示在浏览器完成授权。

```powershell
git init -b main
git add -- README.md .gitignore
git diff --cached
git commit -m "添加项目介绍和忽略规则"
gh repo create my-rag-practice --public --source=. --remote=origin --push
```

这里 `--public` 会公开项目，`--source=.` 指当前目录，`--remote=origin` 关联远程仓库，`--push` 上传已经提交的版本。练习项目如果只想自己看，创建前把 `--public` 改为 `--private`。更多参数可查看 [GitHub CLI 创建仓库说明](https://cli.github.com/manual/gh_repo_create)。

把代码推到 GitHub 后，其他人可以查看源码并自行运行。网页仍需要运行 Python 和 Ollama 的电脑提供服务，`127.0.0.1` 只指向访问者自己的电脑。

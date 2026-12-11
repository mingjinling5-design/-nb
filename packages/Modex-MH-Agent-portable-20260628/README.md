# Modex-MH-Agent-portable-20260628

本目录存放 `Modex-MH-Agent-portable-20260628.zip` 的 GitHub 分卷包。

## 还原方法

双击运行：

```text
rebuild-zip.bat
```

或在 PowerShell 中运行：

```powershell
.\rebuild-zip.ps1
```

还原前，请将 `.part-001` 至 `.part-026` 共 26 个分卷放在本目录，不要混入同名前缀的备份文件。脚本会先检查分卷集合，再写入同目录临时文件；仅在 SHA256 校验通过后替换正式 ZIP。失败时清理临时文件并保留已有 ZIP。

还原完成后，解压 `Modex-MH-Agent-portable-20260628.zip`，再运行：

```text
Modex-MH-Agent\Modex-MH-Agent.exe
```

## 校验

原始压缩包 SHA256：

```text
2BC8CADDB13E1337417698C4292BA55857782ECA8781CB13A9FC4A0D9025B32B
```

## 本地回归测试

在仓库根目录使用 Windows PowerShell 5.1 和 Python 3 运行：

```powershell
python -m unittest discover -s tests -v
```

测试仅在临时目录组合 26 个微型字节分卷，并为脚本副本替换预期哈希；不下载真实分卷，也不解压或运行软件。


# Ben dials Ada's ID, reads her message and answers it.
# Run by demo/record.sh at the same moment as ada.tape.

Output demo/out/ben.mp4

Set Shell "bash"
Set FontFamily "Menlo"
Set FontSize 15
Set Width 1000
Set Height 720
Set Padding 12
Set Framerate 20
Set TypingSpeed 70ms
Set Theme { "name": "veil", "background": "#0f1117", "foreground": "#e5e7eb", "cursor": "#c4b5fd", "selection": "#2a3040", "black": "#0f1117", "red": "#f87171", "green": "#86efac", "yellow": "#facc15", "blue": "#7dd3fc", "magenta": "#c4b5fd", "cyan": "#2dd4bf", "white": "#e5e7eb", "brightBlack": "#6b7280", "brightRed": "#f87171", "brightGreen": "#86efac", "brightYellow": "#facc15", "brightBlue": "#7dd3fc", "brightMagenta": "#c4b5fd", "brightCyan": "#2dd4bf", "brightWhite": "#ffffff" }

Hide
Type "uv run --quiet python demo/chat_app.py 47002" Enter
Sleep 5s
Show

# t = 5: Ada is still filling in her side.
Sleep 5s
Enter
Sleep 1s
Type "Ben"
Down
Type "blue-harbor-42"
Down
# Ada's ID: 127.0.0.1, port 47001.
Type "p4aaa-anxte"
Sleep 300ms
Enter

# Ada's message is written, sent and read by about t = 60.
Sleep 50s

# The reply: no topic, so the visible text answers Ada's.
Type "ok, which door?"
Sleep 500ms
Enter
Sleep 78s

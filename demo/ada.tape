# Ada waits for Ben, then sends the first hidden message.
# Run by demo/record.sh at the same moment as ben.tape.

Output demo/out/ada.mp4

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
Type "uv run --quiet python demo/chat_app.py 47001" Enter
Sleep 5s
Show

# t = 5: the menu. Chat is the first item.
Sleep 1s
Enter
Sleep 1s
Type "Ada"
Down
Type "blue-harbor-42"
Enter
# Waiting for Ben, who connects at about t = 15.
Sleep 7s

# t = 17: the first message, hidden in a text about whales.
Type "meet at noon"
Down
Type "whales in the ocean"
Sleep 500ms
Enter
# Writing takes about half a minute; then Ben's reply arrives.
Sleep 125s

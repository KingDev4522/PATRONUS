import re
with open('backend/ml/mod4_pipeline.py', 'r', encoding='utf-8') as f:
    code = f.read()

code = code.replace('from backend.utils.websocket_manager import manager', 'from backend.utils.emit_log import emit_log, emit_ws_message, cancel_events')
code = re.sub(r'await manager\.emit_log\(([^,]+),\s*(.*?),([^)]+)\)', r'await emit_log(\1, \'SYSTEM\', \2, color=\3)', code)
code = re.sub(r'await manager\.send_result\(([^,]+),\s*({[^}]+})\)', r'await emit_ws_message(\1, \'result\', \2)\n            await emit_ws_message(\1, \'status\', {\'status\': \'COMPLETE\'})', code)

with open('backend/ml/mod4_pipeline.py', 'w', encoding='utf-8') as f:
    f.write(code)
print('Done!')


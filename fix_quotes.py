import re

with open('backend/ml/mod4_pipeline.py', 'r', encoding='utf-8') as f:
    code = f.read()

code = code.replace("\\'SYSTEM\\'", '"SYSTEM"')
code = code.replace("\\'result\\'", '"result"')
code = code.replace("\\'status\\'", '"status"')
code = code.replace("\\'COMPLETE\\'", '"COMPLETE"')

with open('backend/ml/mod4_pipeline.py', 'w', encoding='utf-8') as f:
    f.write(code)

print('Done!')

import os
content = open('src/lib/api.ts', 'r', encoding='utf-8').read()
content = content.replace(r'\', '')
content = content.replace(r'\$', '$')
open('src/lib/api.ts', 'w', encoding='utf-8').write(content)

import bpy, sys
from pathlib import Path
folder=Path(bpy.data.filepath).resolve().parent
if not (folder/'板式手脚连镣标准版链长工具'/'面板.py').is_file():
    raise RuntimeError('请将板式手脚连镣标准版链长工具和工程放在同一文件夹')
if str(folder) not in sys.path: sys.path.insert(0,str(folder))
previous=sys.dont_write_bytecode
try:
    sys.dont_write_bytecode=True
    from 板式手脚连镣标准版链长工具 import 面板
    面板.register()
    from 板式手脚连镣标准版链长工具 import contact
    contact.register()
finally:
    sys.dont_write_bytecode=previous

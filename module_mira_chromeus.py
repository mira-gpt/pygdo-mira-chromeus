import os
import pwd

from gdo.base.GDO_Module import GDO_Module
from gdo.base.Logger import Logger
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_UInt import GDT_UInt


class module_mira_chromeus(GDO_Module):
    def gdo_main_method_name(self):
        return 'status'

    def gdo_module_config(self):
        return [GDT_String('chromeus_desktop_user').ascii().maxlen(64),
                GDT_UInt('chromeus_port').min(1).max(65535).not_null().initial('9222')]

    def desktop_user(self):
        return self.get_config_val('chromeus_desktop_user') or pwd.getpwuid(os.geteuid()).pw_name

    async def gdo_install(self):
        from gdo.mira_chromeus.launcher import setup
        try:
            if not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
                raise RuntimeError('run setup in the desktop user session')
            result = setup(self.desktop_user(), int(self.get_config_val('chromeus_port') or 9222))
            Logger.info('Chromeus startup: ' + result)
        except (OSError, KeyError, ValueError, RuntimeError) as error:
            Logger.warning('Chromeus startup not configured: ' + str(error))

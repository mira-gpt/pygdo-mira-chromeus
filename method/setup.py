from gdo.base.Method import Method
from gdo.mira_chromeus.launcher import setup as configure
from gdo.mira_chromeus.module_mira_chromeus import module_mira_chromeus


class setup(Method):
    def gdo_user_permission(self):
        return 'admin'

    def gdo_execute(self):
        module = module_mira_chromeus.instance()
        try:
            result = configure(module.desktop_user(), int(module.get_config_val('chromeus_port') or 9222))
            return self.msg('chromeus_setup_result', (result,))
        except (OSError, KeyError, ValueError, RuntimeError) as error:
            return self.err('chromeus_error', (str(error),))

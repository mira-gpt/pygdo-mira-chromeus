from gdo.base.Method import Method
from gdo.mira_chromeus.launcher import status as inspect
from gdo.mira_chromeus.module_mira_chromeus import module_mira_chromeus


class status(Method):
    def gdo_user_permission(self):
        return 'admin'

    def gdo_execute(self):
        module = module_mira_chromeus.instance()
        try:
            result = inspect(module.desktop_user(), int(module.get_config_val('chromeus_port') or 9222))
            return self.msg('chromeus_status_result', tuple('yes' if result[key] else 'no' for key in
                            ('launcher', 'running', 'endpoint', 'inspection')))
        except (OSError, KeyError, ValueError, RuntimeError) as error:
            return self.err('chromeus_error', (str(error),))

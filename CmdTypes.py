import mTypes

CmdTypes = mTypes.Enum(
    'EXPORT_TXT_FILE',

    'SERVER_PING_OR_UPDATE',
    'SERVER_PING',
    'UPDATE_TRANSACTIONS',

    'DAY_REORDER',

    'DAY_REPLACE',
    'DAY_EDIT',
    'SWAP_SLOTS',
    'DELETE_SLOT',
    'EDIT_SLOT',
    'MAKE_SLOT',

    'LOGIN',
    'LOGOUT_TEMP',
    'LOGOUT',
    'READ_DB',
    'READ_TXT',
    'READ'
)
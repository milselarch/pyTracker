import mTypes

CmdTypes = mTypes.Enum(
    'EXPORT_TXT_FILE',
    'SERVER_PING',
    'UPDATE_TRANSACTIONS',
    'DAY_REPLACE',
    'DAY_EDIT',
    'CREATE_SLOT',
    'DELETE_SLOT',
    'SWAP_SLOTS',
    'EDIT_SLOT',
    'LOGIN',
    'LOGOUT_TEMP',
    'LOGOUT',
    'READ_DB',
    'READ_TXT',
    'READ'
)
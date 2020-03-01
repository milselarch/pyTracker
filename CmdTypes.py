import mTypes

CmdTypes = mTypes.Enum(
    'SERVER_PING_OR_UPDATE',
    'SERVER_PING',
    'UPDATE_TRANSACTIONS',
    'DAY_REPLACE',
    'DAY_EDIT',
    'CREATE_SLOT',
    'DELETE_SLOT',
    'SWAP_SLOTS',
    'EDIT_SLOT',
    'MAKE_SLOT',
    'LOGIN',
    'LOGOUT_TEMP',
    'LOGOUT',
    'READ_DB',
    'READ_TXT',
    'READ'
)
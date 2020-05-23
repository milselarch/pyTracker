import mTypes

CmdTypes = mTypes.Enum(
    'EXPORT_TXT_FILE',
    'EXPORT_DB_FILE',

    'SERVER_PING_OR_UPDATE',
    'SERVER_PING',
    'UPDATE_TRANSACTIONS',

    'DEFERRED_RENDER_DAY',
    'DAY_REORDER',
    'RESYNC_ALL',

    'DAY_EDIT',
    'SWAP_SLOTS',
    'SAVE_THEN_SWAP',
    'DELETE_SLOT',
    'EDIT_SLOT',
    'MAKE_SLOT',

    'SAVE_SLOT',

    'LOGIN',
    'LOGOUT_TEMP',
    'LOGOUT',
    'READ_DB',
    'READ_TXT',
    'READ',

    'DAY',
    'TIMESLOT',

    'TX_PUSH_MISMATCH',
    'TX_PULL_MISMATCH',
    'TX_RAW_NULL',
)
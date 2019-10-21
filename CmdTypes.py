import mTypes

CmdTypes = mTypes.Enum(
    'UPDATE_TRANSACTIONS',
    'DAY_REPLACE',
    'DAY_EDIT',
    'CREATE_SLOT',
    'DELETE_SLOT',
    'SWAP_SLOTS',
    'EDIT_SLOT',
    'READ_DB',
    'READ_TXT',
    'READ'
)
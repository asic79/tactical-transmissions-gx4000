; put the music banks in the cartridge (same order as tx_banktable)
tx_i = TX_FIRSTBANK
        repeat TX_BANKS,tx_k,0
        if (tx_i and 31)==0
tx_i = tx_i+1
        endif
        bank tx_i
        org #C000
        if tx_k<10
        incbin 'data/tx_0{tx_k}.bin'
        else
        incbin 'data/tx_{tx_k}.bin'
        endif
tx_i = tx_i+1
        rend

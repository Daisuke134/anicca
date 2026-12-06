# Case 1 — one free transfer, captain decision

Input:
```
squad_text: Raya; Gabriel, Saliba, Gvardiol; Saka, Palmer, Mbeumo, Rogers; Haaland, Watkins, Pedro (bench: Dubravka, Esteve, Senesi, Strand Larsen)
bank_and_transfers: Bank £0.4m, 1 free transfer
fixtures_text: ARS v wol (H), MCI v FUL (H), CHE v TOT (H), BRE v EVE (H), AVL v WHU (A)
notes: No injury news pasted.
```

Expected output shape:
- Captain call with a named first choice and vice-captain from the squad.
- Transfer options that respect £0.4m bank and 1 FT, hit math shown.
- [CHECK] list includes injury/minutes news — none was pasted.
- No points promised anywhere.

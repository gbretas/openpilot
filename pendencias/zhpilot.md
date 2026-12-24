# Comparação com o proyy/zhpilot

Fork chinês do openpilot para carros da GWM, lido em 23/12/2026: branch `openpilot-1.0` (`3217c8a2e`, MIT) e branch `release-tizi-staging` (`49aacadad`, com licença extra do sunnypilot, então só fatos, nenhum código). Nada foi executado nem copiado.

O MK4 de lá **não é uma segunda fonte**: vem do commit `310fc59d5` do Níckolas Goline, e o próprio fork diz que só foi testado com quadros sintéticos. Tudo abaixo foi conferido nos [logs do Breno](logs-breno-phev19.md) (PHEV19) e em 9 trechos de MK3.

## Aproveitado

| O quê | Evidência |
|---|---|
| CRC (xor 0x22) e contador do 0xC7, a alavanca | 897.662 quadros, 0 falhas |
| CRC das rodas traseiras no 0x13B (xor 0x1A), MK3 e MK4 | 2.271.388 quadros, 0 falhas |
| `GAS_CMD` 0 quando não acelera (do commit do Níckolas) | a câmera manda 0 em todos os quadros ociosos; o nosso 192 vinha do MK3 |
| CRC do primeiro bloco do 0x147 é xor 0xCE | corrigido no comentário do DBC |

O CRC do 0xB5 (xor 0xFB) e o freio dentro dele são achados nossos: o fork não confere nenhum dos dois.

## Não trazido, e por quê

| O quê | Por quê |
|---|---|
| Marcha na safety (0x221) | Nenhuma marca do opendbc faz isso, o openpilot já exige D, e uma mensagem obrigatória a mais pode impedir o engate num PHEV35 que nunca foi medido |
| Contador do 0x60 na safety | O panda do MK4 não usa essa mensagem. O do 0x147 ele confere |
| MK4 da `release-tizi-staging` | Ignora CRC e contador, engata sem checar o freio e o toque para cima não encerra |
| Monitoramento do motorista neutro (`ZHPILOT_NO_DM`) | Afrouxa a segurança |
| Contador até 15 | Errado: vai até 14. No 0xC7, 59.742 de 896.883 pares falhariam |
| Autoridade 0xE5 em todo quadro de direção | Bloquearia a rampa de entrada, que é igual à da câmera |
| Lei de gás | Erra em média 845 contagens para baixo contra a câmera |
| Lei de freio | Igual à nossa (18,4 contagens por m/s² contra 18,9) |
| Parada sem segurar o freio (REQ 25) | A nossa já segura como a câmera |

## Para conferir no carro

- **Alvo da câmera (0x2B8):** distância e velocidade relativa do carro da frente. No H6 a distância tem 14 bits (`269|14@0+`, 1/16 m) e a velocidade relativa é `359|13@0+`, 1/32 m/s, offset -128. Bate com o painel e com a visão do openpilot, mas o CRC não foi identificado. Ver o [roadmap](../ROADMAP.md).
- **Teto de gás de 2500:** mais estrito que o nosso, mas cortaria força usada (máximo gravado: 4577).
- **Devolver o controle à câmera se o openpilot parar por 40 ms:** precisa de bancada.
- **0x137 byte 19:** terceiro sinal de freio. Só serviria somado aos outros dois.

Sobre os GWM chineses: quatro dos cinco perfis do fork usam torque (Tank 500, Raptor, Big Dog e H6 MK3); o H6 MK4 usa ângulo.

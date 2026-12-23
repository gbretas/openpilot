# Roadmap — Haval H6 PHEV35 (`h6-mk4`)

Itens futuros. Nada aqui está implementado. Pendências do dia a dia ficam em [pendencias/ideias.md](pendencias/ideias.md).

## 1. Parar em sinal vermelho e placa de pare

- **Objetivo:** usar o Experimental Mode do openpilot para parar em semáforo vermelho e placa de pare.
- **Pré-requisitos:** longitudinal do openpilot estável e validado no PHEV35 (parada, arrancada, rampa).
- **Abordagem:** ligar o Experimental Mode no H6 sem mudar o modelo. Validar em rotas gravadas e depois em trajetos curtos.

## 2. Reduzir em lombadas

- **Objetivo:** chegar às lombadas já devagar.
- **Pré-requisitos:** longitudinal do openpilot estável; o planner aceitar um limite de velocidade externo.
- **Abordagens:**
  - (a) Mapa: dados do OSM (`traffic_calming=bump/hump`) mais GPS, convertidos em limite de velocidade antes do ponto.
  - (b) Visão: um detector leve próprio (lombada, placa ou pintura de lombada) rodando em paralelo no device e passando um limite de velocidade para o planner longitudinal. Avaliar o custo de GPU no comma.
  - (c) Ver o que o sunnypilot e o frogpilot já têm antes de escrever do zero.

## 3. Melhorar a visão com modelos auxiliares

- **Objetivo:** reconhecer coisas que o modelo da comma não trata bem no Brasil: lombada, buraco, placas brasileiras.
- **Pré-requisitos:** rlogs e vídeos do próprio carro, rotulados; os itens 1 e 2 funcionando.
- **Abordagem:** o modelo de direção da comma é treinado por eles com dados massivos, e retreinar não é prático. O caminho realista é somar modelos auxiliares próprios, treinados e validados com os dados do carro, com a safety do panda limitando o que eles podem comandar.
- **Regras de segurança:**
  - roda em processo separado;
  - a saída só pode **reduzir** a velocidade-alvo; nunca acelera e nunca esterça;
  - limites de desaceleração e de jerk;
  - falha, timeout ou baixa confiança = sem efeito;
  - o panda continua limitando tudo;
  - aviso na tela quando estiver agindo;
  - toggle para desligar.
- **Infra:**
  - inferência sempre no device, a poucos Hz, sem atrasar o modelo principal;
  - treino no PC do Gustavo e no Mac mini M4 Pro 48 GB via MPS; nuvem paga só para treinos maiores ou rotulagem;
  - validar offline em rotas gravadas antes de ir para o carro.

## 4. Sensores de estacionamento e ponto cego

- **Objetivo:** mapear no CAN os sensores de estacionamento e o BSM (`RADAR_BEHIND`) do PHEV35. O H6 não tem radar frontal nem lidar.
- **Pré-requisitos:** o hardware CAN do Gustavo.
- **Abordagem:** gravar rotas com cada sensor acionado isolado e mapear os sinais no cabana.

## 5. PR limpo upstream do MK4 (opcional)

- **Objetivo:** propor o suporte ao MK4 na comma.
- **Pré-requisitos:** decisão do Gustavo; checklist da comma completo; rota pública do PHEV35.
- **Abordagem:** um PR sem os modos de engate, separado do fork. O freio já desliga tudo, como a comma exige.

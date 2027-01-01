# Produção de anúncios do Ofertas da Boa

A [versão 8](v8/) é a referência aprovada. O projeto guarda as mídias e a receita. A montagem usa os arquivos locais e pode ser repetida sem gerar voz ou música novamente.

| Material | Local |
|---|---|
| Instruções, exemplos e editor | [Skill do projeto](../.agents/skills/ofertas-da-boa/SKILL.md) |
| Identificação da marca, curadoria e legendas | [Assinatura](assinatura/) |
| Inserção completa de Maria Júlia, usada uma vez por anúncio | [Marca e curadoria em WAV](assinatura/marca-e-curadoria.wav) |
| Trilha original 00 | [Instrumental da versão 8](v8/fontes/m.mp3) |
| Dez instrumentais e prévias com voz | [Player local](trilhas/ouvir.html) e [arquivos](trilhas/) |
| Narrações individuais | [Versão 3](v3/audio/vozes/) e [versão 8](v8/fontes/) |
| Filmes, gravações, efeitos e tempos da versão aprovada | [Fontes de edição](v8/fontes/) |
| Origem das filmagens e permissões pendentes | [Ficha da versão 8](v8/fontes.md) |

As falas da impressora e da WAP na versão 8 são respectivamente `0.mp3` e `16.mp3`. A assinatura completa já inclui os dois trechos. Para uma nova edição, mantenha mídia, narração, tempos, ficha de produção e referências na pasta da própria edição. Pesquise as filmagens conforme o produto.

## Cópia para outro computador

Execute `python3 anuncios/empacotar.py` na raiz para atualizar as cópias de áudio da skill e recriar os dois pacotes. O arquivo `receita-ofertas-da-boa.zip` contém apenas a skill com seus recursos. O arquivo `kit-ofertas-da-boa.zip` inclui também o conteúdo desta tabela, as instruções do projeto e o empacotador. As edições históricas completas ficam no projeto original.

Extraia o kit em uma pasta vazia, preserve a pasta oculta `.agents` e prepare as dependências descritas na skill. O kit não contém credenciais, o ambiente Python instalado nem uma cópia do modelo de voz. Para gerar novas falas de Maria Júlia é preciso acesso ao ElevenLabs.

import asyncio,edge_tts,json
scripts={
0:['Sabe aqueles potes','que ficam todos iguais?','Olha essa mini impressora.','Você escreve o nome','no celular,','imprime no papel adesivo','e cola direto no pote.','E como ela é térmica,','nem precisa de cartucho.','Pra comprar,','clica no link da bio.'],
1:['Você gosta da gema','molinha ou bem firme?','Esse ovinho aqui','vai na panela','junto com os ovos.','Conforme a água esquenta,','ele muda de cor.','Aí é só olhar a marca','do ponto que você gosta.','Quer um?','Clica no link da bio','pra comprar.'],
6:['Suco de laranja','direto no copo?','Olha como funciona.','Você coloca a metade','da laranja,','fecha a tampa','e aperta o botão.','Ele espreme a fruta','e o suco sai aqui,','por esse biquinho.','Pra comprar o seu,','clica no link da bio.'],
13:['Vai fazer uma saladinha','com milho fresco?','Olha esse debulhador.','Você encaixa a espiga','aqui no meio','e pressiona.','Os grãos caem direto','nesse potinho.','Daí é só tirar a tampa','e levar pra panela.','Gostou?','Clica no link da bio','pra comprar.'],
16:['Caiu café no sofá?','Olha esse bico','da extratora da Uáp.','Você borrifa,','esfrega com a escovinha','e puxa a água suja','de volta pro reservatório.','Dá pra usar também','no banco do carro.','Pra comprar a sua,','clica no link da bio.']}
async def run(i,s):
 a=[]
 with open(f'{i}.mp3','wb') as f:
  async for t in edge_tts.Communicate(' '.join(s),'pt-BR-FranciscaNeural',rate='+4%',boundary='WordBoundary').stream():
   if t['type']=='audio':f.write(t['data'])
   else:a.append([t['text'],t['offset']/1e7,t['duration']/1e7])
 print(i,len(a),len(' '.join(s).split()),a[-1]);json.dump(a,open(f'{i}.json','w'))
if __name__=='__main__':
 for i,s in scripts.items():asyncio.run(run(i,s))

#!/bin/bash
set -euo pipefail
cd /opt/ofertas-vitrine
wp() {
    docker exec -i -u www-data ofertas-vitrine-wordpress-1 php -r "require 'wp-load.php'; $1"
}
wp 'foreach(get_posts(["post_status"=>["publish","draft"],"fields"=>"ids","numberposts"=>-1]) as $id){
    if($a=odb_alvo_preco($id)) echo json_encode($a)."\n";
}' | docker exec -i -w /app ofertas-vitrine-coleta-1 python -B -c "$(cat precos.py)" |
wp 'while(($line=fgets(STDIN))!==false){
    $p=json_decode($line,true,512,JSON_THROW_ON_ERROR);
    $ok=odb_salvar_preco((int)$p["id"],$p);
    echo "Produto ",$p["id"],": ",$ok?(isset($p["centavos"])?"R$ ".number_format($p["centavos"]/100,2,",","."):"retirado"):"não gravado","\n";
}'

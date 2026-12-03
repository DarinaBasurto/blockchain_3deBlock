"""Cuestionarios de repaso que cierran cada uno de los seis pasos de la UI.

Cada pregunta tiene cuatro opciones (A-D). ``correcta`` es el índice (0=A,
1=B, 2=C, 3=D) de la opción correcta dentro de ``opciones``. Las preguntas
combinan lo que se hace en cada página con teoría de blockchain.
"""

from __future__ import annotations

from typing import TypedDict

LETRAS = ("A", "B", "C", "D")


class Pregunta(TypedDict):
    pregunta: str
    opciones: list[str]
    correcta: int
    explicacion: str


class Repaso(TypedDict):
    titulo: str
    preguntas: list[Pregunta]


REPASO: dict[int, Repaso] = {1: {'titulo': 'Vista general',
     'preguntas': [{'pregunta': '¿Qué propiedad de SHA-256 hace que cambiar un solo bit de la '
                                'cabecera produzca un hash completamente distinto?',
                    'opciones': ['La resistencia a la preimagen.',
                                 'El efecto avalancha.',
                                 'El determinismo de la función.',
                                 'La longitud fija de la salida.'],
                    'correcta': 1,
                    'explicacion': 'En una buena función hash, un cambio mínimo en la entrada '
                                   'altera en promedio la mitad de los bits de la salida; por eso '
                                   'el minero no puede «ajustar» el hash poco a poco.'},
                   {'pregunta': 'En la carrera PoW del simulador, ¿por qué el bloque ganador no '
                                'tiene que ser el de hash más bajo posible?',
                    'opciones': ['Porque N0 siempre encuentra el hash más bajo y los demás solo '
                                 'validan.',
                                 'Porque los hashes nunca se comparan entre sí, ni siquiera en un '
                                 'empate.',
                                 'Porque la dificultad baja automáticamente cuando hay muchos '
                                 'nodos.',
                                 'Porque basta cualquier hash con los ceros requeridos: el primero '
                                 'que lo encuentra lo difunde y detiene a los demás.'],
                    'correcta': 3,
                    'explicacion': 'La dificultad es un umbral, no una competencia por el mínimo. '
                                   'El «hash menor» solo se usa para desempatar candidatos '
                                   'simultáneos.'},
                   {'pregunta': '¿Por qué PoW resiste los ataques Sybil (crear muchas identidades '
                                'falsas)?',
                    'opciones': ['Porque cada nodo debe registrarse ante una autoridad central.',
                                 'Porque una firma Ed25519 impide crear más de una dirección por '
                                 'persona.',
                                 'Porque la influencia depende del trabajo computacional aportado, '
                                 'no del número de identidades.',
                                 'Porque la red limita a 20 el número máximo de nodos.'],
                    'correcta': 2,
                    'explicacion': 'Crear mil identidades no da más poder si no se aporta más '
                                   'cómputo; el voto efectivo es la potencia de hash.'},
                   {'pregunta': 'El nodo i prueba los nonces i, i+N, i+2N… ¿Qué garantiza ese '
                                'reparto?',
                    'opciones': ['Que ningún nonce se pruebe dos veces, así el trabajo de los '
                                 'nodos no se solapa.',
                                 'Que el nodo con el índice más bajo gane siempre la carrera.',
                                 'Que todos los nodos tarden exactamente lo mismo en encontrar un '
                                 'hash.',
                                 'Que el hash ganador sea el menor de todos los posibles.'],
                    'correcta': 0,
                    'explicacion': 'Es una partición del espacio de búsqueda: cada nonce pertenece '
                                   'a un único nodo.'},
                   {'pregunta': '¿En qué consiste un «ataque del 51 %» en una red PoW?',
                    'opciones': ['En robar las claves privadas de más de la mitad de los nodos de '
                                 'la red.',
                                 'En controlar la mayoría del poder de cómputo para reescribir '
                                 'bloques recientes o censurar transacciones.',
                                 'En llenar más de la mitad de la mempool con transacciones '
                                 'falsas.',
                                 'En aprobar un bloque con el 51 % de los votos en lugar de dos '
                                 'tercios.'],
                    'correcta': 1,
                    'explicacion': 'Con mayoría de cómputo, el atacante puede producir una cadena '
                                   'alternativa más rápido que el resto y hacer que la red la '
                                   'adopte.'},
                   {'pregunta': 'Tras minar, la recompensa de 50 queda «pendiente». ¿Por qué '
                                'esperar 6 confirmaciones antes de poder gastarla?',
                    'opciones': ['Porque el minero debe pagar una comisión a los 6 nodos que '
                                 'confirman después.',
                                 'Porque la firma de la recompensa tarda 6 bloques en poder '
                                 'verificarse.',
                                 'Porque la dificultad de la red se recalcula cada 6 bloques.',
                                 'Porque si el bloque queda fuera por una cadena más larga, la '
                                 'recompensa desaparece; esperar evita que ya se haya gastado.'],
                    'correcta': 3,
                    'explicacion': 'Es la «maduración» de la recompensa (coinbase): cuanto más '
                                   'profundo está el bloque, menos probable es que se revierta.'},
                   {'pregunta': '¿Por qué dos nodos pueden tener mempools distintas en el mismo '
                                'instante?',
                    'opciones': ['Porque la mempool se reparte por turnos entre los nodos.',
                                 'Porque solo el minero ganador de la ronda tiene mempool.',
                                 'Porque cada nodo mantiene su propia mempool y las transacciones '
                                 'se propagan con retraso o se rechazan localmente.',
                                 'Porque cada nodo cifra su mempool con una clave distinta.'],
                    'correcta': 2,
                    'explicacion': 'No existe una mempool global: es un estado local de cada nodo '
                                   'hasta que el consenso fija el orden en un bloque.'},
                   {'pregunta': 'La página indica que on-chain solo van hashes y metadatos. Para '
                                'una declaración patrimonial, ¿qué riesgo evita?',
                    'opciones': ['Exponer datos personales en un registro inmutable que después no '
                                 'se podría borrar.',
                                 'Que el bloque no alcance la dificultad requerida.',
                                 'Que el minero cobre una recompensa mayor por bloques pesados.',
                                 'Que la mempool rechace transacciones con texto largo.'],
                    'correcta': 0,
                    'explicacion': 'Lo que entra en una blockchain queda replicado para siempre; '
                                   'por eso los datos sensibles se dejan fuera y solo se publica '
                                   'su huella.'},
                   {'pregunta': '¿Qué problema del dinero digital resolvió PoW sin necesidad de un '
                                'intermediario de confianza?',
                    'opciones': ['La falsificación de firmas digitales.',
                                 'El doble gasto, al fijar un orden de transacciones que es muy '
                                 'costoso reescribir.',
                                 'La privacidad de los montos transferidos.',
                                 'La lentitud de los pagos internacionales.'],
                    'correcta': 1,
                    'explicacion': 'Las firmas ya existían; lo nuevo fue un orden global aceptado '
                                   'por todos sin una autoridad central.'},
                   {'pregunta': 'Si en Configurar subes la dificultad PoW de 3 a 5, ¿cuánto crece '
                                'aproximadamente el trabajo esperado?',
                    'opciones': ['Unas 2 veces.',
                                 'Unas 32 veces (2⁵).',
                                 'Unas 100 veces (10²).',
                                 'Unas 256 veces (16²).'],
                    'correcta': 3,
                    'explicacion': 'Cada cero hexadecimal extra divide entre 16 la probabilidad de '
                                   'acierto: dos ceros más son 16 × 16 = 256.'}]},
 2: {'titulo': 'Red y nodos',
     'preguntas': [{'pregunta': 'En una red P2P real, ¿cómo llega un bloque nuevo a todos los '
                                'nodos?',
                    'opciones': ['Un servidor central lo distribuye a todos los nodos registrados.',
                                 'El minero lo envía directamente a cada uno de los nodos de la '
                                 'red.',
                                 'Cada nodo lo descarga periódicamente desde el bloque génesis.',
                                 'Por difusión (gossip): cada nodo lo valida y lo reenvía a sus '
                                 'pares.'],
                    'correcta': 3,
                    'explicacion': 'No hay un centro: la información se propaga de vecino en '
                                   'vecino, y cada uno valida antes de reenviar.'},
                   {'pregunta': 'En el simulador, ¿qué ocurre si un nodo altera su copia local de '
                                'la cadena?',
                    'opciones': ['La alteración se propaga a todos los nodos en la siguiente '
                                 'difusión.',
                                 'Los demás nodos adoptan la versión alterada por ser la más '
                                 'reciente.',
                                 'Su copia deja de ser válida, pero los demás nodos conservan la '
                                 'versión correcta.',
                                 'La red entera se detiene hasta que alguien repare el bloque.'],
                    'correcta': 2,
                    'explicacion': 'Cada nodo valida de forma independiente; una copia alterada no '
                                   'reemplaza a las válidas.'},
                   {'pregunta': '¿Qué es un fork temporal?',
                    'opciones': ['Dos bloques válidos a la misma altura, minados casi a la vez, '
                                 'que dividen la red por un momento.',
                                 'Un bloque inválido que algunos nodos aceptan por error.',
                                 'Una copia de seguridad de la cadena guardada en otro nodo.',
                                 'Un cambio de software que todos los nodos adoptan a la vez.'],
                    'correcta': 0,
                    'explicacion': 'Se resuelve cuando una de las ramas recibe el siguiente bloque '
                                   'y pasa a ser la más larga.'},
                   {'pregunta': 'En PoW, la regla de la «cadena más larga» debe entenderse '
                                'realmente como…',
                    'opciones': ['La cadena con más transacciones.',
                                 'La cadena con más trabajo acumulado.',
                                 'La cadena con la marca de tiempo más reciente.',
                                 'La cadena que guarda la mayoría de los nodos.'],
                    'correcta': 1,
                    'explicacion': 'Contar bloques solo equivale a contar trabajo si todos tienen '
                                   'la misma dificultad, como en este simulador.'},
                   {'pregunta': 'Ante dos cadenas de igual longitud, el simulador conserva la '
                                'primera que recibió. ¿Qué se logra con esa regla?',
                    'opciones': ['Garantizar que se quede la cadena con el hash más bajo.',
                                 'Descartar siempre la segunda cadena por considerarla '
                                 'fraudulenta.',
                                 'Repartir las recompensas entre los mineros de ambas ramas.',
                                 'Evitar cambiar de rama sin una ventaja real, lo que hace estable '
                                 'la decisión de cada nodo.'],
                    'correcta': 3,
                    'explicacion': 'Cambiar de rama en cada empate haría oscilar a los nodos; solo '
                                   'una cadena estrictamente más larga justifica el cambio.'},
                   {'pregunta': '¿Qué significa que la finalidad en PoW sea probabilística?',
                    'opciones': ['Que los bloques se aceptan o rechazan al azar.',
                                 'Que un bloque es definitivo en cuanto se mina.',
                                 'Que un bloque nunca es definitivo al 100 %, pero la probabilidad '
                                 'de revertirlo cae con cada confirmación.',
                                 'Que la finalidad depende de un sorteo entre validadores.'],
                    'correcta': 2,
                    'explicacion': 'Por eso se esperan confirmaciones; en PoS con votación de 2/3 '
                                   'la finalidad puede ser inmediata.'},
                   {'pregunta': '¿Por qué Red.difundir_bloque() entrega copias hechas con '
                                'copy.deepcopy?',
                    'opciones': ['Para simular que cada nodo tiene su propia copia: si uno '
                                 'modifica la suya, no altera la de los demás.',
                                 'Para que todos los nodos compartan el mismo objeto y ahorren '
                                 'memoria.',
                                 'Para cifrar el bloque antes de entregarlo a cada nodo.',
                                 'Para volver a firmar el bloque con la clave de cada receptor.'],
                    'correcta': 0,
                    'explicacion': 'En una red real cada nodo tiene su propia memoria; deepcopy '
                                   'reproduce ese aislamiento dentro de un solo proceso.'},
                   {'pregunta': '¿En qué se diferencia el modelo UTXO de Bitcoin del modelo de '
                                'cuentas de Ethereum?',
                    'opciones': ['UTXO no necesita firmas; el modelo de cuentas sí.',
                                 'UTXO gasta salidas no gastadas de transacciones anteriores; el '
                                 'de cuentas guarda un saldo por dirección.',
                                 'El modelo de cuentas hace imposible el doble gasto; UTXO no.',
                                 'Son el mismo modelo con nombres distintos.'],
                    'correcta': 1,
                    'explicacion': 'En UTXO el saldo es la suma de monedas no gastadas; en cuentas '
                                   'es un número que se actualiza en cada transacción.'},
                   {'pregunta': 'En la tabla de nodos, ¿qué distingue el saldo «pendiente» del '
                                '«disponible»?',
                    'opciones': ['El pendiente es lo que el nodo ya envió pero nadie ha '
                                 'confirmado.',
                                 'El disponible solo cuenta lo recibido de otros nodos, no lo '
                                 'minado.',
                                 'Son el mismo valor mostrado en dos columnas para comparar.',
                                 'El pendiente incluye recompensas que aún no maduran; solo el '
                                 'disponible se puede gastar o apostar.'],
                    'correcta': 3,
                    'explicacion': 'Las recompensas maduran a las 6 confirmaciones; mientras tanto '
                                   'no cuentan para gastos ni para apuestas PoS.'},
                   {'pregunta': '¿Qué caracteriza a un nodo completo (full node)?',
                    'opciones': ['Es el nodo que más bloques ha minado.',
                                 'Guarda solo las cabeceras de los bloques.',
                                 'Valida por sí mismo cada bloque y transacción, en lugar de '
                                 'confiar en lo que le diga otro nodo.',
                                 'Lo administra una autoridad central de la red.'],
                    'correcta': 2,
                    'explicacion': 'Los nodos ligeros guardan solo cabeceras y dependen de pruebas '
                                   'de Merkle; los completos verifican todo.'}]},
 3: {'titulo': 'Consensos PoS/PoA',
     'preguntas': [{'pregunta': '¿Por qué los consensos tolerantes a fallas bizantinas (BFT) '
                                'exigen más de dos tercios de votos?',
                    'opciones': ['Porque dos tercios es el mínimo para que un bloque cumpla la '
                                 'dificultad.',
                                 'Porque así se reduce el tiempo de minado a un tercio.',
                                 'Porque así toleran hasta un tercio de participantes maliciosos '
                                 'sin aprobar dos bloques en conflicto.',
                                 'Porque un tercio de los nodos siempre está desconectado.'],
                    'correcta': 2,
                    'explicacion': 'Dos mayorías de 2/3 siempre comparten más de 1/3 de '
                                   'participantes, que tendrían que haber votado dos veces.'},
                   {'pregunta': 'En una ronda PoS con apuesta total A = 300, ¿cuál es el peso a '
                                'favor mínimo V para que se cumpla 3V ≥ 2A?',
                    'opciones': ['200', '150', '151', '300'],
                    'correcta': 0,
                    'explicacion': '3V ≥ 600 → V ≥ 200. La mayoría simple (151) no basta; hacen '
                                   'falta dos tercios.'},
                   {'pregunta': '¿En qué consiste el problema «nothing at stake» de PoS?',
                    'opciones': ['En que los validadores no tienen saldo para apostar.',
                                 'En que votar en varias ramas a la vez no cuesta nada, así que un '
                                 'validador podría apoyarlas todas.',
                                 'En que nadie quiere apostar porque no hay recompensa.',
                                 'En que los bloques PoS no contienen transacciones.'],
                    'correcta': 1,
                    'explicacion': 'En PoW cada rama cuesta cómputo; en PoS firmar es gratis, por '
                                   'eso se necesitan castigos.'},
                   {'pregunta': '¿Por qué el sorteo usa SHA256(semilla | prev_hash | número | '
                                'intento) en lugar de una función random?',
                    'opciones': ['Porque es más rápido que generar un número aleatorio.',
                                 'Porque así nadie puede conocer la semilla del sorteo.',
                                 'Porque garantiza que siempre gane quien más apostó.',
                                 'Porque es determinista y verificable: cualquier nodo puede '
                                 'recalcular quién debía proponer.'],
                    'correcta': 3,
                    'explicacion': 'Un sorteo que nadie más puede reproducir no se puede auditar; '
                                   'con un hash, todos llegan al mismo proponente.'},
                   {'pregunta': '¿Cómo mitiga el slashing el problema «nothing at stake»?',
                    'opciones': ['Aumentando la dificultad para el validador sospechoso.',
                                 'Expulsando de la red a cualquiera que vote «no».',
                                 'Confiscando la apuesta de quien firma bloques fraudulentos o en '
                                 'conflicto.',
                                 'Repartiendo la apuesta del proponente entre todos los votantes.'],
                    'correcta': 2,
                    'explicacion': 'Hace que portarse mal tenga un costo económico real, como lo '
                                   'tiene la electricidad en PoW.'},
                   {'pregunta': 'En el sorteo PoS, N0 apuesta 300 y N1 apuesta 100. ¿Qué '
                                'probabilidad tiene N0 de ser elegido proponente?',
                    'opciones': ['75 %', '50 %', '33 %', '100 %'],
                    'correcta': 0,
                    'explicacion': 'El sorteo es ponderado por la apuesta: 300 / (300 + 100) = '
                                   '0,75.'},
                   {'pregunta': '¿Qué distingue a PoA de PoW y de PoS?',
                    'opciones': ['No usa firmas digitales para validar los bloques.',
                                 'Su seguridad se basa en la identidad y reputación de validadores '
                                 'conocidos, no en trabajo ni en capital.',
                                 'Cualquier persona puede convertirse en validador sin permiso.',
                                 'Es el más descentralizado de los tres mecanismos.'],
                    'correcta': 1,
                    'explicacion': 'Si una autoridad actúa mal, se la identifica y responde con su '
                                   'reputación o legalmente.'},
                   {'pregunta': 'Con autoridades N0, N1 y N2 y la regla (altura − 1) mod 3, ¿quién '
                                'propone el bloque de altura 5?',
                    'opciones': ['N0', 'N2', 'Cualquiera de las tres, por sorteo.', 'N1'],
                    'correcta': 3,
                    'explicacion': '(5 − 1) mod 3 = 1, que corresponde a N1.'},
                   {'pregunta': '¿Por qué PoA encaja en redes permissionadas como consorcios o '
                                'entidades públicas?',
                    'opciones': ['Porque garantiza el anonimato total de los validadores.',
                                 'Porque necesita mineros con hardware especializado.',
                                 'Porque los participantes ya se conocen, pueden rendir cuentas y '
                                 'el consenso es rápido y barato.',
                                 'Porque no requiere firmas ni validación de bloques.'],
                    'correcta': 2,
                    'explicacion': 'Es el caso de un sistema de declaraciones con órganos de '
                                   'control identificados.'},
                   {'pregunta': 'El bloque PoA guarda poa_proof en la cabecera. ¿Por qué importa '
                                'que el hash final del bloque lo incluya?',
                    'opciones': ['Porque así, alterar la prueba (proponente, firma o autoridades) '
                                 'cambia el hash del bloque y se detecta.',
                                 'Porque así el bloque cumple la dificultad PoW sin minar.',
                                 'Porque permite recuperar la clave privada de la autoridad.',
                                 'Porque así el contenido de las declaraciones queda en la '
                                 'cabecera.'],
                    'correcta': 0,
                    'explicacion': 'Todo lo que está bajo el hash queda sellado por el '
                                   'encadenamiento.'}]},
 4: {'titulo': 'Cadena',
     'preguntas': [{'pregunta': '¿Qué permite una prueba de Merkle (Merkle proof)?',
                    'opciones': ['Demostrar que una transacción está en un bloque con unos log₂(n) '
                                 'hashes, sin descargar todas las transacciones.',
                                 'Demostrar el saldo de una dirección sin recorrer la cadena.',
                                 'Cifrar las transacciones de un bloque para que nadie las lea.',
                                 'Sustituir la firma Ed25519 de cada transacción.'],
                    'correcta': 0,
                    'explicacion': 'Es lo que usan los nodos ligeros: basta la cabecera y la ruta '
                                   'de hashes hasta la raíz.'},
                   {'pregunta': 'En la demo de alteración cambias el nonce de un bloque ya minado. '
                                '¿Qué detecta la validación?',
                    'opciones': ['Nada, porque el nonce no forma parte de la cabecera.',
                                 'Que el hash recalculado ya no coincide con el almacenado (y casi '
                                 'seguro ya no cumple la dificultad).',
                                 'Solo que la raíz de Merkle cambió.',
                                 'Que la firma de la primera transacción es inválida.'],
                    'correcta': 1,
                    'explicacion': 'El nonce está en la cabecera: cambiarlo cambia el hash del '
                                   'bloque.'},
                   {'pregunta': '¿Por qué el hash del bloque se calcula solo sobre la cabecera y '
                                'no sobre todas las transacciones?',
                    'opciones': ['Porque las transacciones no influyen en la validez del bloque.',
                                 'Para poder cambiar una transacción sin afectar el hash.',
                                 'Porque las transacciones ya están firmadas y no hace falta.',
                                 'Porque la raíz de Merkle de la cabecera ya compromete a todas '
                                 'las transacciones, y la cabecera es pequeña.'],
                    'correcta': 3,
                    'explicacion': 'Hashear una cabecera pequeña es barato, y aun así cualquier '
                                   'cambio en una transacción se nota.'},
                   {'pregunta': 'Si un bloque tiene 3 transacciones, ¿cómo arma merkle_root() el '
                                'primer nivel del árbol?',
                    'opciones': ['Descarta la tercera transacción y hashea solo el par (1,2).',
                                 'Hashea las tres transacciones juntas en un solo paso.',
                                 'Duplica el último tx_id y hashea los pares (1,2) y (3,3).',
                                 'Añade un tx_id vacío y hashea los pares (1,2) y (3,vacío).'],
                    'correcta': 2,
                    'explicacion': 'Con un número impar de nodos en un nivel, el último se '
                                   'empareja consigo mismo.'},
                   {'pregunta': '¿Por qué el bloque génesis es especial en la validación?',
                    'opciones': ['Porque no tiene bloque anterior, así que todos los nodos deben '
                                 'compartirlo como punto de partida fijo.',
                                 'Porque lo mina el nodo más rápido de la red.',
                                 'Porque contiene todas las recompensas futuras.',
                                 'Porque se puede modificar sin invalidar la cadena.'],
                    'correcta': 0,
                    'explicacion': 'Si dos nodos parten de génesis distintos, sus cadenas nunca '
                                   'serán compatibles.'},
                   {'pregunta': '¿Por qué las claves de los nodos se derivan con '
                                'PBKDF2-HMAC-SHA256 y 200 000 iteraciones?',
                    'opciones': ['Porque PBKDF2 es más rápido que SHA-256 para firmar.',
                                 'Porque las iteraciones encarecen los ataques de fuerza bruta y '
                                 'evitan guardar la clave privada en claro.',
                                 'Porque así se cifran los bloques antes de difundirlos.',
                                 'Porque así se calcula la raíz de Merkle del bloque.'],
                    'correcta': 1,
                    'explicacion': 'Una derivación lenta a propósito hace que adivinar la '
                                   'contraseña de origen sea muy costoso.'},
                   {'pregunta': '¿Qué garantiza la firma digital de una transacción que su hash '
                                'por sí solo no garantiza?',
                    'opciones': ['Integridad: que el contenido no cambió.',
                                 'Confidencialidad: que nadie más puede leerla.',
                                 'Validez económica: que el monto es positivo.',
                                 'Autenticidad: que la emitió quien posee la clave privada.'],
                    'correcta': 3,
                    'explicacion': 'Un hash detecta cambios, pero cualquiera puede recalcularlo; '
                                   'solo el dueño de la clave puede firmar.'},
                   {'pregunta': 'En una cadena PoW de altura 10, un atacante altera el bloque 2. '
                                '¿Qué tendría que hacer para que su versión fuera aceptada?',
                    'opciones': ['Solo volver a minar el bloque 2.',
                                 'Modificar el bloque génesis para que coincida.',
                                 'Volver a minar el bloque 2 y los 8 siguientes, y además superar '
                                 'a la cadena honesta.',
                                 'Conseguir la firma de N0 sobre el bloque alterado.'],
                    'correcta': 2,
                    'explicacion': 'Cada bloque posterior guarda el hash del anterior; por eso el '
                                   'costo crece con la profundidad.'},
                   {'pregunta': '¿Qué propiedad de las funciones hash impide encontrar dos '
                                'transacciones distintas con el mismo tx_id?',
                    'opciones': ['La resistencia a colisiones.',
                                 'El efecto avalancha.',
                                 'La resistencia a la preimagen.',
                                 'El determinismo.'],
                    'correcta': 0,
                    'explicacion': 'Colisión = dos entradas distintas con el mismo hash; la '
                                   'preimagen es encontrar una entrada para un hash dado.'},
                   {'pregunta': '¿Por qué el proyecto usa siempre canonical_json (claves '
                                'ordenadas, sin espacios) para hashear y firmar?',
                    'opciones': ['Porque así el JSON queda cifrado.',
                                 'Porque el mismo dato debe producir siempre los mismos bytes; si '
                                 'no, el hash y la firma cambiarían entre nodos.',
                                 'Porque así el bloque ocupa menos memoria.',
                                 'Porque así el JSON es más legible para las personas.'],
                    'correcta': 1,
                    'explicacion': '{"a":1,"b":2} y {"b":2, "a":1} son el mismo objeto pero '
                                   'distintos bytes; la serialización canónica elimina esa '
                                   'ambigüedad.'}]},
 5: {'titulo': 'Prueba ZKP',
     'preguntas': [{'pregunta': '¿Cuáles son las tres propiedades que debe cumplir una prueba de '
                                'conocimiento cero?',
                    'opciones': ['Confidencialidad, integridad y disponibilidad.',
                                 'Completitud, solidez y conocimiento cero.',
                                 'Atomicidad, consistencia y aislamiento.',
                                 'Autenticidad, no repudio y cifrado.'],
                    'correcta': 1,
                    'explicacion': 'Un probador honesto convence, uno tramposo no, y el '
                                   'verificador no aprende nada más que la verdad del enunciado.'},
                   {'pregunta': 'En la prueba Schnorr del simulador, ¿qué ecuación comprueba el '
                                'verificador?',
                    'opciones': ['s = r + cx', 'Y = sG', 'R = cY', 'sG = R + cY'],
                    'correcta': 3,
                    'explicacion': 's = r + cx requiere conocer x; el verificador solo usa valores '
                                   'públicos y comprueba sG = rG + cxG = R + cY.'},
                   {'pregunta': '¿Qué significa que una prueba de conocimiento cero sea «sólida» '
                                '(soundness)?',
                    'opciones': ['Que el verificador aprende el secreto al final de la prueba.',
                                 'Que la prueba siempre se acepta, conozca o no el secreto el '
                                 'probador.',
                                 'Que quien no conoce el secreto no puede convencer al '
                                 'verificador, salvo con probabilidad despreciable.',
                                 'Que la prueba ocupa muy poco espacio.'],
                    'correcta': 2,
                    'explicacion': 'La solidez protege al verificador; la propiedad de '
                                   'conocimiento cero protege al probador.'},
                   {'pregunta': '¿Por qué el valor aleatorio r debe ser nuevo en cada prueba?',
                    'opciones': ['Porque si se reutiliza r con dos desafíos distintos, se puede '
                                 'despejar el secreto x de las dos respuestas.',
                                 'Porque así la prueba ocupa menos bytes.',
                                 'Porque r se publica y no puede repetirse en la cadena.',
                                 'Porque r debe cumplir la dificultad PoW.'],
                    'correcta': 0,
                    'explicacion': 'Con s₁ = r + c₁x y s₂ = r + c₂x se obtiene x = (s₁ − s₂)/(c₁ − '
                                   'c₂). Por eso se usa secrets y no random.'},
                   {'pregunta': '¿Qué hace la transformación de Fiat–Shamir?',
                    'opciones': ['Cifra la prueba para que solo el verificador la lea.',
                                 'Reemplaza el desafío aleatorio del verificador por el hash de '
                                 'los datos públicos de la prueba.',
                                 'Exige dos verificadores independientes.',
                                 'Añade una firma Ed25519 a la prueba.'],
                    'correcta': 1,
                    'explicacion': 'Así la prueba deja de ser interactiva: se puede generar una '
                                   'vez y verificar después, como en una transacción.'},
                   {'pregunta': '¿Por qué el desafío de la prueba incluye el emisor y el '
                                'message_hash de la declaración?',
                    'opciones': ['Para que el verificador pueda reconstruir el contenido de la '
                                 'declaración.',
                                 'Para que la verificación sea más rápida.',
                                 'Para que el minero pueda cobrar la recompensa.',
                                 'Para atar la prueba a esa declaración y a ese emisor, de modo '
                                 'que no sirva para otra.'],
                    'correcta': 3,
                    'explicacion': 'Sin ese contexto, alguien podría copiar una prueba válida y '
                                   'pegarla en otra transacción.'},
                   {'pregunta': '¿Qué añaden los zk-SNARK respecto a una prueba Schnorr como la de '
                                'esta página?',
                    'opciones': ['Solo permiten probar que se conoce una clave privada.',
                                 'Requieren que el verificador conozca el secreto.',
                                 'Permiten probar enunciados arbitrarios (cualquier cálculo) con '
                                 'pruebas cortas y verificación rápida.',
                                 'No usan ninguna criptografía de curvas elípticas.'],
                    'correcta': 2,
                    'explicacion': 'Schnorr prueba una sola relación (conocer x); los SNARK '
                                   'prueban cualquier circuito, por ejemplo «mi patrimonio supera '
                                   'X».'},
                   {'pregunta': 'Si la declaración ya lleva una prueba ZKP, ¿por qué la '
                                'transacción sigue firmada con Ed25519?',
                    'opciones': ['Porque son garantías distintas: la firma autentica a quien envía '
                                 'la tx y la ZKP prueba que conoce el secreto de la declaración.',
                                 'Porque la ZKP no funciona sin una firma que la cifre.',
                                 'Porque Ed25519 oculta el contenido de la declaración.',
                                 'No hace falta: la firma es redundante y el nodo la ignora.'],
                    'correcta': 0,
                    'explicacion': 'El nodo verifica ambas antes de aceptar la transacción en la '
                                   'mempool.'},
                   {'pregunta': '¿Por qué es segura la curva secp256k1 para esta prueba?',
                    'opciones': ['Porque usa números primos pequeños que se verifican rápido.',
                                 'Porque no se conoce un algoritmo eficiente para obtener x a '
                                 'partir de Y = xG en esa curva.',
                                 'Porque sus parámetros son secretos.',
                                 'Porque la curva cambia en cada prueba.'],
                    'correcta': 1,
                    'explicacion': 'Es el problema del logaritmo discreto en curvas elípticas; '
                                   'secp256k1 es la misma curva que usa Bitcoin.'},
                   {'pregunta': '¿Qué se gana al publicar solo el hash de la declaración on-chain?',
                    'opciones': ['Que el contenido se pueda reconstruir a partir del hash si hace '
                                 'falta.',
                                 'Que el contenido quede cifrado y se pueda descifrar después.',
                                 'Que la dificultad de minado sea menor.',
                                 'Que cualquiera pueda comprobar después que un documento coincide '
                                 'con ese hash, sin que la cadena revele su contenido.'],
                    'correcta': 3,
                    'explicacion': 'Un hash no es cifrado: no se puede revertir, solo comparar.'}]},
 6: {'titulo': 'Bitácora',
     'preguntas': [{'pregunta': '¿Qué diferencia a la bitácora de eventos de la propia blockchain?',
                    'opciones': ['Son lo mismo: la bitácora es la cadena vista con otro formato.',
                                 'La bitácora se valida con PoW y la cadena no.',
                                 'La cadena se borra cada 50 bloques y la bitácora la respalda.',
                                 'La bitácora es un registro local y truncado para explicar la '
                                 'simulación; la cadena es el registro replicado y verificado por '
                                 'consenso.'],
                    'correcta': 3,
                    'explicacion': 'La bitácora ayuda a entender; la cadena es la fuente de '
                                   'verdad.'},
                   {'pregunta': 'La vista muestra solo los últimos 50 eventos. ¿Qué implica eso '
                                'para una auditoría?',
                    'opciones': ['Que los eventos antiguos también se borran de la cadena.',
                                 'Que la cadena solo conserva los últimos 50 bloques.',
                                 'Que no sirve como historial completo: para auditar el pasado hay '
                                 'que recorrer la cadena.',
                                 'Que los eventos antiguos siguen visibles si se usa un filtro.'],
                    'correcta': 2,
                    'explicacion': 'Los bloques no se pierden; solo el registro de eventos de la '
                                   'interfaz está limitado.'},
                   {'pregunta': '¿Por qué un registro de solo anexado (append-only) facilita la '
                                'auditoría?',
                    'opciones': ['Porque no se pueden editar ni borrar entradas pasadas sin dejar '
                                 'evidencia.',
                                 'Porque se escribe más rápido que una base de datos normal.',
                                 'Porque ocupa menos espacio en disco.',
                                 'Porque oculta los datos a quien no tiene permiso.'],
                    'correcta': 0,
                    'explicacion': 'En una blockchain, «solo anexar» se refuerza con el '
                                   'encadenamiento de hashes.'},
                   {'pregunta': 'Desde un nodo con 200 disponibles envías una moneda de 1000. ¿Qué '
                                'registra la bitácora?',
                    'opciones': ['Un bloque nuevo con la transacción.',
                                 'Un rechazo por saldo disponible insuficiente.',
                                 'Un castigo (slashing) al emisor.',
                                 'Una recompensa madura para el receptor.'],
                    'correcta': 1,
                    'explicacion': 'La validación ocurre antes de entrar a la mempool; el evento '
                                   'explica el motivo.'},
                   {'pregunta': '¿Qué papel cumple un explorador de bloques (block explorer) en '
                                'una red pública?',
                    'opciones': ['Mina bloques en nombre de los usuarios.',
                                 'Custodia las claves privadas de las direcciones.',
                                 'Aprueba o rechaza las transacciones.',
                                 'Permite a cualquiera consultar bloques, transacciones y '
                                 'direcciones leyendo la cadena, sin confiar en el emisor.'],
                    'correcta': 3,
                    'explicacion': 'Es como esta bitácora, pero construida a partir de la cadena '
                                   'completa y abierta a todos.'},
                   {'pregunta': '¿Qué secuencia de eventos esperas ver para la recompensa de un '
                                'bloque minado?',
                    'opciones': ['Aparece directamente como madura en cuanto se mina.',
                                 'Solo se registra cuando el minero la gasta.',
                                 'Primero queda registrada como pendiente al minar el bloque y, 6 '
                                 'confirmaciones después, como madura.',
                                 'Aparece como rechazo hasta que madura.'],
                    'correcta': 2,
                    'explicacion': 'La bitácora muestra ambos momentos de la recompensa.'},
                   {'pregunta': '¿Por qué conviene registrar también las operaciones rechazadas y '
                                'no solo las aceptadas?',
                    'opciones': ['Porque demuestran que las reglas se aplican y ayudan a detectar '
                                 'intentos de fraude.',
                                 'Porque las rechazadas se incluyen en el siguiente bloque.',
                                 'Porque generan una recompensa para quien las detecta.',
                                 'Porque aceleran la validación de los bloques.'],
                    'correcta': 0,
                    'explicacion': 'Un sistema que solo muestra éxitos no permite auditar si los '
                                   'controles funcionan.'},
                   {'pregunta': 'Intentas registrar dos veces una declaración inicial del mismo '
                                'emisor y ejercicio. ¿Qué verás en la bitácora?',
                    'opciones': ['Dos bloques, cada uno con una de las declaraciones.',
                                 'Un rechazo por declaración inicial duplicada.',
                                 'Un castigo (slashing) al emisor.',
                                 'Una recompensa por la segunda declaración.'],
                    'correcta': 1,
                    'explicacion': 'La regla de negocio permite una sola declaración inicial por '
                                   'emisor y ejercicio.'},
                   {'pregunta': 'En un sistema de declaraciones patrimoniales sobre blockchain, '
                                '¿cómo se equilibran transparencia y privacidad?',
                    'opciones': ['Publicando todo en claro, porque la transparencia es total.',
                                 'Publicando todo cifrado con la clave pública del declarante.',
                                 'Sin usar blockchain, porque es incompatible con la privacidad.',
                                 'Publicando el hash y los metadatos para verificar la integridad, '
                                 'y dejando el contenido sensible fuera de la cadena.'],
                    'correcta': 3,
                    'explicacion': 'Incluso cifrado, un dato on-chain queda expuesto para siempre '
                                   'si la clave se filtra o el cifrado se rompe.'},
                   {'pregunta': '¿Cómo se reparten el trabajo Simulacion._evento() y '
                                'renderEvents()?',
                    'opciones': ['El frontend crea los eventos y el backend solo los guarda.',
                                 'Los eventos se guardan dentro de cada bloque y renderEvents() '
                                 'los extrae.',
                                 'El backend registra los eventos con _evento() y el frontend solo '
                                 'los filtra y los muestra con renderEvents().',
                                 'renderEvents() valida las firmas antes de mostrar cada evento.'],
                    'correcta': 2,
                    'explicacion': 'Separar registro y presentación evita que la interfaz pueda '
                                   'alterar lo que ocurrió.'}]}}

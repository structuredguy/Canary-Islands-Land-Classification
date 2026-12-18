/* ============================================================================
   Tarea 5 (Urbanismo Canarias / Derecho Estatal) en SWI-Prolog + s(CASP)
   Archivo: Tareas/Tarea_5/tarea5_scasp.pl

   Ejecucion directa (batch):
     swipl -q -s Tareas/Tarea_5/tarea5_scasp.pl -g run_case -t halt

   Exportar resultados y arboles de prueba a JSON (desacoplado de los visores):
     swipl -q -s Tareas/Tarea_5/tarea5_scasp.pl -g export_json -t halt

   Uso interactivo en REPL de SWI-Prolog:
     ?- [Tareas/Tarea_5/tarea5_scasp].
     ?- ?-- calificacion_y_multa(Obra, Cal, Min, Max, MInfMin, MInfMax, Art).
     ?- ??-+ calificacion_y_multa(kiosko_retranqueo, Cal, Min, Max, MInfMin, MInfMax, Art).
     ?- ??-+ calificacion_y_multa(reparacion_saneamiento, Cal, Min, Max, MInfMin, MInfMax, Art).
     ?- ??-+ calificacion_y_multa(modificacion_rampa, Cal, Min, Max, MInfMin, MInfMax, Art).
   ============================================================================ */

:- use_module(library(scasp)).
:- use_module(library(scasp/human)).
:- use_module(library(solution_sequences)).
:- use_module(library(http/json)).

% ----------------------------------------------------------------------------
% 0. Plantillas legibles (#pred) para arboles de justificacion s(CASP)
% ----------------------------------------------------------------------------

:- style_check(-singleton).
#pred obra(O) :: '@(O) es una actuacion del expediente'.
#pred bajo_orden_ejecucion(O) :: '@(O) esta amparada por la orden de ejecucion municipal'.
#pred acabado_interior_no_protegido(O) :: '@(O) es sustitucion de acabado interior en edificio no protegido'.
#pred obra_exterior_no_general(O) :: '@(O) es obra exterior que no modifica de forma general la fachada'.
#pred nueva_planta_o_prefabricada(O) :: '@(O) es construccion de nueva planta o instalacion prefabricada'.
#pred incumple_retranqueo(O) :: '@(O) invade la zona de retranqueo trasera'.
#pred no_legalizable(O) :: '@(O) no resulta legalizable conforme al planeamiento'.
#pred edificio_no_catalogado(E) :: 'el edificio @(E) no esta catalogado ni protegido'.
#pred exenta_titulo_urbanistico(O, Art) :: '@(O) esta EXENTA de titulo habilitante por @(Art)'.
#pred titulo_habilitante(O, Tit, Art) :: '@(O) requiere @(Tit) segun @(Art)'.
#pred obra_mayor(O) :: '@(O) tiene la consideracion de obra mayor (Art. 2.g LSENPC)'.
#pred obra_menor(O) :: '@(O) tiene la consideracion de obra menor (Art. 2.h LSENPC)'.
#pred tipo_especifico_art_381_b(O) :: '@(O) encaja en el tipo especifico del Art. 381.b LSENPC (prevalente ex Arts. 374 y 394.2)'.
#pred calificacion_y_multa(O, Cal, Min, Max, MMin, MMax, Art) :: '@(O) -> @(Cal), multa @(Min)-@(Max) EUR (mitad inferior @(MMin)-@(MMax) EUR) por @(Art)'.
#pred error_imputacion_ayuntamiento(O, Motivo) :: 'El Ayuntamiento yerra sobre @(O): @(Motivo)'.
:- style_check(+singleton).

% ----------------------------------------------------------------------------
% 1. Hechos del caso (Tarea 5)
% ----------------------------------------------------------------------------

municipio_regimen(comun).
riesgo_sanitario_urgente(vertido_aguas_negras).
edificio_no_catalogado(edificio_comunidad).

obra(reparacion_saneamiento).
obra(pintado_pasillos).
obra(pintado_fachada_trasera).
obra(modificacion_rampa).
obra(kiosko_retranqueo).

bajo_orden_ejecucion(reparacion_saneamiento).
acabado_interior_no_protegido(pintado_pasillos).
obra_exterior_no_general(pintado_fachada_trasera).
obra_conservacion_instalacion(modificacion_rampa).

nueva_planta_o_prefabricada(kiosko_retranqueo).
incumple_retranqueo(kiosko_retranqueo).
no_legalizable(kiosko_retranqueo).

% En el enunciado, la rampa es un hecho tecnicamente indeterminado:
% sin informe pericial puede ser obra menor (reperfilado superficial)
% u obra mayor (afeccion estructural o condiciones de seguridad CTE).
% s(CASP) genera automaticamente ambos mundos legales posibles.
obra_mayor(kiosko_retranqueo).
obra_mayor(modificacion_rampa) :- not obra_menor(modificacion_rampa).

obra_menor(pintado_fachada_trasera).
obra_menor(modificacion_rampa) :- not obra_mayor(modificacion_rampa).

% ----------------------------------------------------------------------------
% 2. Pregunta 1: Competencia del Alcalde, obligatoriedad y consecuencias
% ----------------------------------------------------------------------------

competencia_alcalde_orden(si_regimen_comun, 'LSENPC Arts. 268.1, 269.5, 272.1-2, 274; RIPLUC Arts. 50-53; LBRL Arts. 21.1.m, 21.1.s, 25.2.a/j; LMC Art. 31') :-
    municipio_regimen(comun),
    riesgo_sanitario_urgente(vertido_aguas_negras).

competencia_alcalde_orden(matiz_gran_poblacion, 'LBRL Art. 127.1 (en gran poblacion corresponde a la Junta de Gobierno Local salvo delegacion o urgencia)') :-
    riesgo_sanitario_urgente(vertido_aguas_negras).

competencia_alcalde_orden(matiz_plazo_5_dias, 'RIPLUC Art. 52.1 y LPACAP Art. 32 (5 dias es exiguo para reconstruir tanquilla; procede pedir ampliacion sin suspender ejecutividad)') :-
    bajo_orden_ejecucion(reparacion_saneamiento).

cumplimiento_obligatorio_comunidad('Obligatorio: TRLSRU Arts. 15.1.b, 17.3, 17.4 (limite 50 pct), 17.5.b; LSENPC Arts. 268.1, 272.1; LPH Art. 10.1.a; LPACAP Arts. 38, 39.1, 98').

consecuencia_incumplimiento(ejecucion_subsidiaria, 'A costa de la Comunidad por via de apremio', 'LSENPC Art. 272.3.a; LPACAP Arts. 101-102').
consecuencia_incumplimiento(multas_coercitivas, 'Hasta 10 multas mensuales, maximo 10 pct coste estimado cada una', 'LSENPC Art. 272.3.b; LPACAP Art. 103').
consecuencia_incumplimiento(ejecucion_por_sustitucion, 'Regimen subsidiario de sustitucion del propietario', 'LSENPC Art. 272.3 y Arts. 262-264').
consecuencia_incumplimiento(sancion_urbanistica_leve, 'Multa de 60 a 6.000 EUR por incumplir orden de ejecucion', 'LSENPC Arts. 372.2 y 373.a').
consecuencia_incumplimiento(responsabilidad_individual_comunero, 'Propietarios que se opongan o demoren responden individualmente', 'LPH Art. 10.2.b').
consecuencia_incumplimiento(danos_y_perjuicios, 'Danos a vecinos y a la red municipal', 'CC Arts. 1902, 1907; LSENPC Art. 404').

% ----------------------------------------------------------------------------
% 3. Pregunta 2: Junta de Propietarios y titulo habilitante municipal
% ----------------------------------------------------------------------------

acuerdo_junta(O, no_requiere_para_aprobar_obra, 'LPH Art. 10.1.a y 20.c (la Junta solo fija derrama y pago ex Art. 10.2.a)') :-
    bajo_orden_ejecucion(O).
acuerdo_junta(O, si_requiere_acuerdo_previo, 'LPH Art. 17 (obras voluntarias anadidas al margen de la orden)') :-
    obra(O),
    not bajo_orden_ejecucion(O).

% Exenciones legales (derrotan la regla general de licencia/comunicacion)
exenta_titulo_urbanistico(O, art_331_4_orden_ejecucion) :-
    bajo_orden_ejecucion(O).
exenta_titulo_urbanistico(O, art_333_1_c_acabados_interiores) :-
    acabado_interior_no_protegido(O),
    edificio_no_catalogado(edificio_comunidad),
    not bajo_orden_ejecucion(O).

% Regla general con logica por defecto (solo aplica si NO esta exenta)
titulo_habilitante(O, exenta_sin_licencia_ni_comunicacion, Art) :-
    exenta_titulo_urbanistico(O, Art).

titulo_habilitante(O, licencia_urbanistica, art_330_1_c_d_y_trlsru_11_4_lic) :-
    nueva_planta_o_prefabricada(O),
    not exenta_titulo_urbanistico(O, _).

titulo_habilitante(O, comunicacion_previa, art_332_1_a_y_b) :-
    obra_exterior_no_general(O),
    edificio_no_catalogado(edificio_comunidad),
    not exenta_titulo_urbanistico(O, _).

titulo_habilitante(O, comunicacion_previa_o_licencia_si_afecta_rasante, art_332_1_a_o_330_1_f_k) :-
    obra_conservacion_instalacion(O),
    not exenta_titulo_urbanistico(O, _).

% ----------------------------------------------------------------------------
% 4. Preguntas 3 y 4: Tipificacion, lex specialis y horquillas de multa
% ----------------------------------------------------------------------------

% Principio de especialidad (LSENPC Arts. 374 y 394.2):
% El tipo especifico del Art. 381.b desplaza al tipo general del Art. 372.3.a.
tipo_especifico_art_381_b(O) :-
    incumple_retranqueo(O),
    no_legalizable(O).

calificacion_y_multa(O, atipica_exenta, 0, 0, 0, 0, Art) :-
    exenta_titulo_urbanistico(O, Art).

calificacion_y_multa(O, grave_especifica, 3000, 80000, 3000, 41500, art_381_b_lex_specialis) :-
    tipo_especifico_art_381_b(O),
    not exenta_titulo_urbanistico(O, _).

calificacion_y_multa(O, grave_general, 6001, 150000, 6001, 78000, art_372_3_a_y_373_b) :-
    obra_mayor(O),
    not tipo_especifico_art_381_b(O),
    not exenta_titulo_urbanistico(O, _).

calificacion_y_multa(O, leve, 60, 6000, 60, 3030, art_372_3_a_in_fine_y_373_a) :-
    obra_menor(O),
    not tipo_especifico_art_381_b(O),
    not exenta_titulo_urbanistico(O, _).

% Diagnostico de los errores del Ayuntamiento al calificar todo como grave general
error_imputacion_ayuntamiento(reparacion_saneamiento, 'Actuacion exenta por orden de ejecucion (Art. 331.4 LSENPC); en todo caso seria leve, nunca grave').
error_imputacion_ayuntamiento(pintado_pasillos, 'Acabado interior exento (Art. 333.1.c LSENPC); en interpretacion estricta seria leve').
error_imputacion_ayuntamiento(pintado_fachada_trasera, 'Si hay infraccion por omitir comunicacion previa (Art. 332.1.b), pero es obra menor -> LEVE (Art. 372.3.a in fine)').
error_imputacion_ayuntamiento(modificacion_rampa, 'No es automaticamente grave: exige informe tecnico que acredite obra mayor (Art. 2.g); si es obra menor -> LEVE').
error_imputacion_ayuntamiento(kiosko_retranqueo, 'Es grave, pero debe tipificarse por el tipo especifico del Art. 381.b (3.000-80.000 EUR) y no por el Art. 373.b (Arts. 374 y 394.2)').

% ----------------------------------------------------------------------------
% 5. Driver de ejecucion en Prolog (usa scasp/2 y human_justification_tree/2)
% ----------------------------------------------------------------------------

run_case :-
    writeln('===================================================================='),
    writeln('  TAREA 5 - MODELO COMPUTACIONAL EN SWI-PROLOG + s(CASP)'),
    writeln('===================================================================='),
    nl,
    writeln('--- 1) COMPETENCIA, OBLIGATORIEDAD Y CONSECUENCIAS ---'),
    forall(
        scasp(competencia_alcalde_orden(Aspecto, Base), []),
        format('  [Competencia] ~w -> ~w~n', [Aspecto, Base])
    ),
    forall(
        scasp(cumplimiento_obligatorio_comunidad(Oblig), []),
        format('  [Obligatorio] ~w~n', [Oblig])
    ),
    forall(
        scasp(consecuencia_incumplimiento(Tipo, Desc, Art), []),
        format('  [Incumplimiento] ~w: ~w (~w)~n', [Tipo, Desc, Art])
    ),
    nl,
    writeln('--- 2) JUNTA DE PROPIETARIOS Y TITULO HABILITANTE ---'),
    forall(
        ( obra(O),
          distinct(t(O, Ac, ArtJ, Tit, ArtU),
                   scasp((acuerdo_junta(O, Ac, ArtJ), titulo_habilitante(O, Tit, ArtU)), []))
        ),
        format('  ~w~n    Junta: ~w (~w)~n    Titulo: ~w (~w)~n', [O, Ac, ArtJ, Tit, ArtU])
    ),
    nl,
    writeln('--- 3 y 4) CALIFICACION CORRECTA Y MULTAS (MUNDOS s(CASP)) ---'),
    forall(
        ( obra(O),
          distinct(c(O, Cal, Min, Max, MMin, MMax, Art),
                   scasp(calificacion_y_multa(O, Cal, Min, Max, MMin, MMax, Art), []))
        ),
        format('  ~w -> ~w | Escala: ~w-~w EUR | Mitad inf. (Art. 398.2): ~w-~w EUR | ~w~n',
               [O, Cal, Min, Max, MMin, MMax, Art])
    ),
    nl,
    writeln('--- ERRORES DETECTADOS EN EL EXPEDIENTE MUNICIPAL ---'),
    forall(
        scasp(error_imputacion_ayuntamiento(O, Mot), []),
        format('  [Error] ~w: ~w~n', [O, Mot])
    ),
    nl,
    writeln('--- ARBOL DE JUSTIFICACION s(CASP): KIOSKO (LEX SPECIALIS) ---'),
    findall(TK, scasp(calificacion_y_multa(kiosko_retranqueo, _, _, _, _, _, _), [tree(TK)]), [TreeK|_]),
    human_justification_tree(TreeK, []),
    nl,
    writeln('--- ARBOL DE JUSTIFICACION s(CASP): SANEAMIENTO (EXENCION ART. 331.4) ---'),
    findall(TS, scasp(calificacion_y_multa(reparacion_saneamiento, _, _, _, _, _, _), [tree(TS)]), [TreeS|_]),
    human_justification_tree(TreeS, []),
    writeln('====================================================================').

% ----------------------------------------------------------------------------
% 6. Exportacion desacoplada a JSON (calculo puro, sin logica de presentacion)
% ----------------------------------------------------------------------------

export_json :-
    source_file(export_json, PlPath),
    file_directory_name(PlPath, Dir),
    atomic_list_concat([Dir, '/tarea5_results.json'], OutPath),
    export_json(OutPath).

export_json(FilePath) :-
    findall(
        _{aspecto: Asp, base: Base},
        distinct(Asp-Base, scasp(competencia_alcalde_orden(Asp, Base), [])),
        CompList
    ),
    findall(Oblig, scasp(cumplimiento_obligatorio_comunidad(Oblig), []), [ObligStr|_]),
    findall(
        _{tipo: Tipo, descripcion: Desc, articulo: ArtC},
        distinct(Tipo-Desc-ArtC, scasp(consecuencia_incumplimiento(Tipo, Desc, ArtC), [])),
        ConsList
    ),
    findall(WorkDict, (obra(O), build_work_dict(O, WorkDict)), WorksList),
    RootDict = _{
        schema_version: '1.0',
        case_id: 'tarea_5_canarias_urbanismo',
        normativa_base: [
            'Ley 4/2017 LSENPC (Canarias)',
            'Decreto 182/2018 RIPLUC (Canarias)',
            'Ley 7/2015 LMC (Canarias)',
            'RDL 7/2015 TRLSRU (Estatal)',
            'Ley 49/1960 LPH (Estatal)',
            'Ley 7/1985 LBRL (Estatal)'
        ],
        q1_orden_ejecucion: _{
            competencia: CompList,
            obligatoriedad: ObligStr,
            consecuencias_incumplimiento: ConsList
        },
        works: WorksList
    },
    setup_call_cleanup(
        open(FilePath, write, Stream, [encoding(utf8)]),
        json_write_dict(Stream, RootDict, [width(100)]),
        close(Stream)
    ),
    format('JSON exportado correctamente en: ~w~n', [FilePath]).

build_work_dict(O, WorkDict) :-
    findall(Ac-ArtJ, distinct(Ac-ArtJ, scasp(acuerdo_junta(O, Ac, ArtJ), [])), [Ac-ArtJ|_]),
    findall(Tit-ArtU, distinct(Tit-ArtU, scasp(titulo_habilitante(O, Tit, ArtU), [])), [Tit-ArtU|_]),
    findall(ErrMsg, distinct(ErrMsg, scasp(error_imputacion_ayuntamiento(O, ErrMsg), [])), [ErrMsg|_]),
    findall(
        w(Cal, Min, Max, MMin, MMax, Art, Tree),
        scasp(calificacion_y_multa(O, Cal, Min, Max, MMin, MMax, Art), [tree(Tree)]),
        RawWorlds
    ),
    dedup_worlds(RawWorlds, [], UniqueWorlds),
    number_worlds(UniqueWorlds, 1, WorldDicts),
    WorkDict = _{
        id: O,
        junta: _{requerimiento: Ac, articulo: ArtJ},
        titulo_habilitante: _{tipo: Tit, articulo: ArtU},
        error_ayuntamiento: ErrMsg,
        worlds: WorldDicts
    }.

dedup_worlds([], _, []).
dedup_worlds([w(Cal, Min, Max, MMin, MMax, Art, Tree)|Rest], Seen, Out) :-
    Key = k(Cal, Min, Max, MMin, MMax, Art),
    (   memberchk(Key, Seen)
    ->  dedup_worlds(Rest, Seen, Out)
    ;   dedup_worlds(Rest, [Key|Seen], Tail),
        Out = [w(Cal, Min, Max, MMin, MMax, Art, Tree)|Tail]
    ).

number_worlds([], _, []).
number_worlds([w(Cal, Min, Max, MMin, MMax, Art, Tree)|Rest], Idx, [Dict|Tail]) :-
    tree_to_dict(Tree, TreeDict),
    Dict = _{
        world_index: Idx,
        calificacion: Cal,
        escala_min_eur: Min,
        escala_max_eur: Max,
        mitad_inf_min_eur: MMin,
        mitad_inf_max_eur: MMax,
        fundamento: Art,
        proof_tree: TreeDict
    },
    Idx1 is Idx + 1,
    number_worlds(Rest, Idx1, Tail).

tree_to_dict(query - [Root], Dict) :-
    !,
    tree_to_dict(Root, Dict).
tree_to_dict(goal_origin(Goal, _) - Children, Dict) :-
    !,
    (   Children == []
    ->  Kind = fact
    ;   Kind = rule
    ),
    term_pred_name(Goal, Pred),
    clean_term_string(Goal, Label),
    maplist(tree_to_dict, Children, ChildDicts),
    Dict = _{kind: Kind, predicate: Pred, label: Label, children: ChildDicts}.
tree_to_dict(not(Goal) - Children, Dict) :-
    !,
    term_pred_name(Goal, Pred),
    clean_term_string(Goal, GStr),
    atomic_list_concat(['not ', GStr], LabelAtom),
    atom_string(LabelAtom, Label),
    maplist(tree_to_dict, Children, ChildDicts),
    Dict = _{kind: negation, predicate: Pred, label: Label, children: ChildDicts}.
tree_to_dict(chs(Goal) - Children, Dict) :-
    !,
    term_pred_name(Goal, Pred),
    clean_term_string(Goal, GStr),
    atomic_list_concat(['assume ', GStr], LabelAtom),
    atom_string(LabelAtom, Label),
    maplist(tree_to_dict, Children, ChildDicts),
    Dict = _{kind: assumption, predicate: Pred, label: Label, children: ChildDicts}.
tree_to_dict(Term - Children, Dict) :-
    term_pred_name(Term, Pred),
    clean_term_string(Term, Label),
    maplist(tree_to_dict, Children, ChildDicts),
    Dict = _{kind: node, predicate: Pred, label: Label, children: ChildDicts}.

term_pred_name(Term, PredStr) :-
    (   compound(Term)
    ->  functor(Term, F, A),
        atomic_list_concat([F, '/', A], PredAtom),
        atom_string(PredAtom, PredStr)
    ;   term_string(Term, PredStr)
    ).

clean_term_string(Term, Str) :-
    copy_term(Term, Copy),
    term_variables(Copy, Vars),
    bind_anon_vars(Vars),
    format(string(Str), '~w', [Copy]).

bind_anon_vars([]).
bind_anon_vars(['_'|T]) :-
    bind_anon_vars(T).

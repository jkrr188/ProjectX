// Autovervollständigung für den Editor (CodeMirror 5 + show-hint).
// Vorschläge erscheinen beim Tippen, Tab übernimmt, Enter macht einfach eine neue Zeile.

const CM = () => window.CodeMirror;

// ---------------------------------------------------------------------------
// Python
// ---------------------------------------------------------------------------

const PY_KEYWORDS = ("False None True and as assert async await break class continue def del elif else except " +
    "finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case").split(" ");

const PY_BUILTINS = ("print( input( len( range( int( float( str( bool( list( dict( set( tuple( abs( min( max( sum( " +
    "round( sorted( reversed( enumerate( zip( map( filter( any( all( open( type( isinstance( hasattr( getattr( " +
    "setattr( super( divmod( pow( chr( ord( hex( bin( format( repr( iter( next( id( help( dir( vars( " +
    "Exception ValueError TypeError KeyError IndexError ZeroDivisionError FileNotFoundError RuntimeError " +
    "self __init__ __name__ __main__ staticmethod classmethod property").split(" ");

const PY_SNIPPETS = [
    'if __name__ == "__main__":', "def main():", "for i in range(", "while True:", "try:", "except Exception as e:",
    "with open(", "import tkinter as tk", "from tkinter import ttk, messagebox", "import turtle", "import pygame",
    "import numpy as np", "import matplotlib.pyplot as plt", "import pandas as pd", "import random", "import math",
    "import time", "elif ", "else:", "return ", "class ",
];

const WIDGET_METHODS = "pack( grid( place( config( configure( bind( after( destroy( get( insert( delete( focus_set( " +
    "pack_forget( grid_forget( winfo_width( winfo_height( cget( mainloop( title( geometry( resizable( protocol( " +
    "columnconfigure( rowconfigure( update( create_line( create_rectangle( create_oval( create_text( create_polygon( " +
    "create_arc( create_image( create_window( coords( move( itemconfig( find_overlapping( bbox( tag_bind( " +
    "curselection( selection_set( see( set( trace_add( invoke( select( deselect( current(";

const PY_MEMBERS = {
    tkinter: "Tk( Toplevel( Frame( Label( Button( Entry( Text( Canvas( Listbox( Scrollbar( Checkbutton( Radiobutton( " +
        "Scale( Spinbox( Menu( Message( LabelFrame( PanedWindow( OptionMenu( StringVar( IntVar( DoubleVar( BooleanVar( " +
        "PhotoImage( END LEFT RIGHT TOP BOTTOM BOTH X Y N S E W NSEW CENTER HORIZONTAL VERTICAL NORMAL DISABLED " +
        "mainloop( messagebox ttk filedialog simpledialog font scrolledtext",
    "tkinter.ttk": "Button( Label( Entry( Frame( Combobox( Treeview( Notebook( Progressbar( Scale( Spinbox( " +
        "Checkbutton( Radiobutton( Separator( Style( LabelFrame( Scrollbar(",
    "tkinter.messagebox": "showinfo( showwarning( showerror( askyesno( askokcancel( askquestion( askretrycancel(",
    "tkinter.simpledialog": "askstring( askinteger( askfloat(",
    math: "pi e tau inf sqrt( sin( cos( tan( atan2( floor( ceil( log( log10( exp( pow( radians( degrees( hypot( " +
        "factorial( gcd( isclose( fabs(",
    random: "random( randint( choice( choices( shuffle( uniform( sample( seed( randrange( gauss(",
    time: "sleep( time( perf_counter( strftime( localtime( monotonic(",
    os: "path listdir( getcwd( environ makedirs( remove( getenv(",
    sys: "exit( argv version path stdout stderr stdin",
    json: "dumps( loads( dump( load(",
    turtle: "Turtle( Screen( forward( fd( backward( back( left( right( lt( rt( goto( setpos( penup( pendown( " +
        "pencolor( fillcolor( color( begin_fill( end_fill( circle( dot( write( speed( hideturtle( showturtle( " +
        "shape( shapesize( width( pensize( setheading( heading( position( xcor( ycor( home( clear( reset( stamp( " +
        "bgcolor( title( setup( tracer( update( onkey( onkeypress( onclick( listen( ontimer( mainloop( done( " +
        "exitonclick( colormode( register_shape(",
    pygame: "init( quit( display draw event time key mouse font image transform mixer Rect( Surface( Color( " +
        "QUIT KEYDOWN KEYUP MOUSEBUTTONDOWN MOUSEBUTTONUP MOUSEMOTION K_LEFT K_RIGHT K_UP K_DOWN K_SPACE " +
        "K_RETURN K_ESCAPE K_a K_d K_w K_s",
    "pygame.display": "set_mode( flip( update( set_caption( get_surface(",
    "pygame.draw": "rect( circle( line( lines( polygon( ellipse( arc( aaline(",
    "pygame.time": "Clock( get_ticks( delay( wait(",
    "pygame.event": "get( poll( wait(",
    "pygame.key": "get_pressed( name(",
    "pygame.mouse": "get_pos( get_pressed( set_visible(",
    "pygame.font": "Font( SysFont( init(",
    numpy: "array( arange( linspace( zeros( ones( full( eye( random sin( cos( tan( pi e sqrt( exp( log( mean( " +
        "median( std( sum( min( max( argmax( argmin( dot( reshape( concatenate( stack( where( clip( abs( round( " +
        "unique( sort( cumsum( diff( meshgrid( polyfit( float64 int64",
    "numpy.random": "rand( randn( randint( choice( normal( uniform( seed( shuffle( default_rng(",
    "matplotlib.pyplot": "plot( show( figure( subplots( title( xlabel( ylabel( legend( grid( scatter( bar( " +
        "barh( hist( pie( savefig( xlim( ylim( imshow( tight_layout( axhline( axvline( text( annotate( fill_between( " +
        "colorbar( style subplot(",
    pandas: "DataFrame( Series( read_csv( read_json( concat( merge( to_datetime( date_range( pivot_table( isna(",
};

function words(str) {
    return str.split(/\s+/).filter(Boolean);
}

/** Aliase aus den Imports: "import numpy as np" -> np = numpy. */
function pythonAliases(code) {
    const alias = {};
    for (const m of code.matchAll(/^\s*import\s+([\w.]+)(?:\s+as\s+(\w+))?/gm)) alias[m[2] || m[1].split(".")[0]] = m[2] ? m[1] : m[1].split(".")[0];
    for (const m of code.matchAll(/^\s*from\s+([\w.]+)\s+import\s+\(?([\w\s,*]+)\)?/gm)) {
        for (const part of m[2].split(",")) {
            const [name, as] = part.trim().split(/\s+as\s+/);
            if (name && name !== "*") alias[as || name] = `${m[1]}.${name}`;
        }
    }
    return alias;
}

function pythonStarImports(code) {
    return [...code.matchAll(/^\s*from\s+([\w.]+)\s+import\s+\*/gm)].map((m) => m[1]);
}

// ---------------------------------------------------------------------------
// JavaScript / TypeScript / CSS / HTML
// ---------------------------------------------------------------------------

const JS_SNIPPETS = words("console.log( document.querySelector( document.getElementById( document.createElement( " +
    "addEventListener( requestAnimationFrame( setTimeout( setInterval( clearInterval( fetch( JSON.stringify( " +
    "JSON.parse( Math.random( Math.floor( Math.round( Math.max( Math.min( Math.PI Array.from( Object.keys( " +
    "Object.entries( Promise async await function const let return import export default useState( useEffect( " +
    "useRef( useMemo( useCallback( className onClick onChange innerHTML textContent classList style " +
    "querySelectorAll( appendChild( localStorage");

const TS_EXTRA = words("string number boolean any unknown void never interface type Record< Partial< Readonly< " +
    "Promise< Array< keyof typeof as enum implements");

const JS_MEMBERS = {
    console: "log( error( warn( info( table( clear(",
    document: "querySelector( querySelectorAll( getElementById( createElement( body head title addEventListener(",
    Math: "random( floor( ceil( round( max( min( abs( sqrt( pow( sin( cos( atan2( PI hypot( sign(",
    JSON: "stringify( parse(",
    Object: "keys( values( entries( assign( freeze( fromEntries(",
    Array: "from( isArray( of(",
};
const ARRAY_STRING_METHODS = words("map( filter( reduce( forEach( find( findIndex( includes( indexOf( push( pop( " +
    "shift( unshift( slice( splice( join( split( sort( reverse( concat( some( every( length trim( toUpperCase( " +
    "toLowerCase( replace( startsWith( endsWith( padStart( toFixed( then( catch( addEventListener( classList " +
    "style textContent innerHTML appendChild( remove( setAttribute( getContext(");

// ---------------------------------------------------------------------------
// Gemeinsame Logik
// ---------------------------------------------------------------------------

function docWords(cm, exclude) {
    const seen = new Set();
    const text = cm.getValue();
    for (const m of text.matchAll(/[A-Za-z_$][\w$]{2,}/g)) if (m[0] !== exclude) seen.add(m[0]);
    return [...seen];
}

function docMembers(cm) {
    const seen = new Set();
    for (const m of cm.getValue().matchAll(/\.([A-Za-z_$][\w$]{2,})/g)) seen.add(m[1]);
    return [...seen];
}

function rank(list, prefix) {
    const p = prefix.toLowerCase();
    const starts = [], contains = [];
    const seen = new Set();
    for (const item of list) {
        const text = typeof item === "string" ? item : item.text;
        const label = text.replace(/\($/, "");
        if (seen.has(label) || label === prefix) continue;
        seen.add(label);
        const low = label.toLowerCase();
        if (!p || low.startsWith(p)) starts.push(item);
        else if (p.length >= 2 && low.includes(p)) contains.push(item);
    }
    return [...starts, ...contains].slice(0, 40);
}

/** Eintrag mit "(" am Ende: Klammern einfügen, Cursor dazwischen. */
function toCompletion(item, kind) {
    const text = typeof item === "string" ? item : item.text;
    if (text.endsWith("(")) {
        return {
            text: text + ")",
            displayText: text + ")",
            className: "hint-" + (kind || "fn"),
            hint: (cm, data, completion) => {
                cm.replaceRange(completion.text, data.from, data.to, "complete");
                const cur = cm.getCursor();
                cm.setCursor({ line: cur.line, ch: cur.ch - 1 });
            },
        };
    }
    return { text, displayText: text, className: "hint-" + (kind || "word") };
}

function pythonHint(cm) {
    const cur = cm.getCursor();
    const line = cm.getLine(cur.line).slice(0, cur.ch);
    const member = line.match(/([A-Za-z_][\w.]*)\.(\w*)$/);
    const code = cm.getValue();
    if (member) {
        const alias = pythonAliases(code);
        const parts = member[1].split(".");
        const base = alias[parts[0]] || parts[0];
        const full = [base, ...parts.slice(1)].join(".");
        let list = PY_MEMBERS[full] ? words(PY_MEMBERS[full]) : [];
        if (!list.length) list = [...words(WIDGET_METHODS), ...words("append( extend( pop( keys( items( values( split( join( strip( " +
            "replace( format( lower( upper( startswith( endswith( count( index( sort( copy("), ...docMembers(cm)];
        const items = rank(list, member[2]).map((x) => toCompletion(x, "member"));
        return items.length ? { list: items, from: { line: cur.line, ch: cur.ch - member[2].length }, to: cur } : null;
    }
    const word = line.match(/[A-Za-z_]\w*$/);
    if (!word) return null;
    const star = pythonStarImports(code).flatMap((m) => (PY_MEMBERS[m] ? words(PY_MEMBERS[m]) : []));
    const atLineStart = /^\s*[A-Za-z_]\w*$/.test(line);
    const list = [
        ...(atLineStart ? PY_SNIPPETS.map((s) => ({ text: s, kind: "snippet" })) : []),
        ...PY_KEYWORDS.map((k) => ({ text: k, kind: "kw" })),
        ...PY_BUILTINS.map((b) => ({ text: b, kind: "fn" })),
        ...star.map((s) => ({ text: s, kind: "member" })),
        ...Object.keys(pythonAliases(code)).map((a) => ({ text: a, kind: "module" })),
        ...docWords(cm, word[0]).map((w) => ({ text: w, kind: "word" })),
    ];
    const items = rank(list, word[0]).map((x) => toCompletion(x.text, x.kind));
    return items.length ? { list: items, from: { line: cur.line, ch: cur.ch - word[0].length }, to: cur } : null;
}

function jsHint(cm, lang) {
    const cur = cm.getCursor();
    const line = cm.getLine(cur.line).slice(0, cur.ch);
    const member = line.match(/([A-Za-z_$][\w$]*)\.([\w$]*)$/);
    if (member) {
        const known = JS_MEMBERS[member[1]];
        const list = known ? words(known) : [...ARRAY_STRING_METHODS, ...docMembers(cm)];
        const items = rank(list, member[2]).map((x) => toCompletion(x, "member"));
        return items.length ? { list: items, from: { line: cur.line, ch: cur.ch - member[2].length }, to: cur } : null;
    }
    const word = line.match(/[A-Za-z_$][\w$]*$/);
    if (!word) return null;
    const base = CM().hint.javascript ? CM().hint.javascript(cm, { globalScope: {} }) : null;
    const list = [
        ...JS_SNIPPETS.map((s) => ({ text: s, kind: "snippet" })),
        ...(lang === "ts" || lang === "tsx" ? TS_EXTRA.map((t) => ({ text: t, kind: "kw" })) : []),
        ...(base ? base.list.map((t) => ({ text: typeof t === "string" ? t : t.text, kind: "kw" })) : []),
        ...docWords(cm, word[0]).map((w) => ({ text: w, kind: "word" })),
    ];
    const items = rank(list, word[0]).map((x) => toCompletion(x.text, x.kind));
    return items.length ? { list: items, from: { line: cur.line, ch: cur.ch - word[0].length }, to: cur } : null;
}

function cssHint(cm) {
    const res = CM().hint.css ? CM().hint.css(cm) : null;
    if (!res || !res.list.length) return CM().hint.anyword(cm);
    return res;
}

function htmlHint(cm) {
    // In <script>/<style> den passenden Helfer nehmen
    const mode = cm.getModeAt(cm.getCursor()).name;
    if (mode === "javascript") return jsHint(cm, "js");
    if (mode === "css") return cssHint(cm);
    return CM().hint.html ? CM().hint.html(cm) : null;
}

const HINTERS = { python: pythonHint, js: jsHint, jsx: jsHint, ts: jsHint, tsx: jsHint, css: cssHint, html: htmlHint };

/**
 * Aktiviert Vorschläge beim Tippen. getLang() liefert die bestätigte Sprache oder null (= aus).
 */
export function setupCompletion(cm, getLang) {
    const keys = {
        Up: (c, h) => h.moveFocus(-1),
        Down: (c, h) => h.moveFocus(1),
        PageUp: (c, h) => h.moveFocus(-h.menuSize() + 1, true),
        PageDown: (c, h) => h.moveFocus(h.menuSize() - 1, true),
        Tab: (c, h) => h.pick(),
        Esc: (c, h) => h.close(),
        Enter: (c, h) => { h.close(); c.execCommand("newlineAndIndent"); },
    };

    cm.on("inputRead", (c, change) => {
        const lang = getLang();
        if (!lang || c.state.completionActive || change.origin === "paste" || change.origin === "complete") return;
        const typed = change.text.join("");
        if (!/^[\w.$<-]$/.test(typed)) return;
        const tok = c.getTokenAt(c.getCursor());
        if (tok.type && /comment|string/.test(tok.type) && lang !== "html") return;
        const hinter = HINTERS[lang];
        if (!hinter) return;
        c.showHint({
            hint: (cm2) => hinter(cm2, lang),
            completeSingle: false,
            closeCharacters: /[\s()[\]{};:>,=]/,
            customKeys: keys,
            container: document.body,
        });
    });
}

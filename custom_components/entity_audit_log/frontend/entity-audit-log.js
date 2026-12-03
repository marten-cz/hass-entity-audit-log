// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: ee, getOwnPropertySymbols: te, getPrototypeOf: ne } = Object, f = globalThis, re = f.trustedTypes, ie = re ? re.emptyScript : "", ae = f.reactiveElementPolyfillSupport, p = (e, t) => e, m = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? ie : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, h = (e, t) => !l(e, t), g = {
	attribute: !0,
	type: String,
	converter: m,
	reflect: !1,
	useDefault: !1,
	hasChanged: h
};
Symbol.metadata ??= Symbol("metadata"), f.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var _ = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = g) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? g;
	}
	static _$Ei() {
		if (this.hasOwnProperty(p("elementProperties"))) return;
		let e = ne(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(p("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(p("properties"))) {
			let e = this.properties, t = [...ee(e), ...te(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? m : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? m : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? h)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
_.elementStyles = [], _.shadowRootOptions = { mode: "open" }, _[p("elementProperties")] = /* @__PURE__ */ new Map(), _[p("finalized")] = /* @__PURE__ */ new Map(), ae?.({ ReactiveElement: _ }), (f.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var v = globalThis, oe = (e) => e, y = v.trustedTypes, se = y ? y.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, ce = "$lit$", b = `lit$${Math.random().toFixed(9).slice(2)}$`, x = "?" + b, le = `<${x}>`, S = document, C = () => S.createComment(""), w = (e) => e === null || typeof e != "object" && typeof e != "function", T = Array.isArray, ue = (e) => T(e) || typeof e?.[Symbol.iterator] == "function", E = "[ 	\n\f\r]", D = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, de = /-->/g, fe = />/g, O = RegExp(`>|${E}(?:([^\\s"'>=/]+)(${E}*=${E}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), pe = /'/g, me = /"/g, he = /^(?:script|style|textarea|title)$/i, k = ((e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}))(1), A = Symbol.for("lit-noChange"), j = Symbol.for("lit-nothing"), ge = /* @__PURE__ */ new WeakMap(), M = S.createTreeWalker(S, 129);
function _e(e, t) {
	if (!T(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return se === void 0 ? t : se.createHTML(t);
}
var ve = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = D;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === D ? c[1] === "!--" ? o = de : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = O) : (he.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = O) : o = fe : o === O ? c[0] === ">" ? (o = i ?? D, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? O : c[3] === "\"" ? me : pe) : o === me || o === pe ? o = O : o === de || o === fe ? o = D : (o = O, i = void 0);
		let d = o === O && e[t + 1].startsWith("/>") ? " " : "";
		a += o === D ? n + le : l >= 0 ? (r.push(s), n.slice(0, l) + ce + n.slice(l) + b + d) : n + b + (l === -2 ? t : d);
	}
	return [_e(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, N = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = ve(t, n);
		if (this.el = e.createElement(l, r), M.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = M.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(ce)) {
					let t = u[o++], n = i.getAttribute(e).split(b), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? be : r[1] === "?" ? xe : r[1] === "@" ? Se : I
					}), i.removeAttribute(e);
				} else e.startsWith(b) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (he.test(i.tagName)) {
					let e = i.textContent.split(b), t = e.length - 1;
					if (t > 0) {
						i.textContent = y ? y.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], C()), M.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], C());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === x) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(b, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += b.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = S.createElement("template");
		return n.innerHTML = e, n;
	}
};
function P(e, t, n = e, r) {
	if (t === A) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = w(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = P(e, i._$AS(e, t.values), i, r)), t;
}
var ye = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? S).importNode(t, !0);
		M.currentNode = r;
		let i = M.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new F(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new Ce(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = M.nextNode(), a++);
		}
		return M.currentNode = S, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, F = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = j, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = P(this, e, t), w(e) ? e === j || e == null || e === "" ? (this._$AH !== j && this._$AR(), this._$AH = j) : e !== this._$AH && e !== A && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? ue(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== j && w(this._$AH) ? this._$AA.nextSibling.data = e : this.T(S.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = N.createElement(_e(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new ye(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = ge.get(e.strings);
		return t === void 0 && ge.set(e.strings, t = new N(e)), t;
	}
	k(t) {
		T(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(C()), this.O(C()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = oe(e).nextSibling;
			oe(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, I = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = j, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = j;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = P(this, e, t, 0), a = !w(e) || e !== this._$AH && e !== A, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = P(this, r[n + o], t, o), s === A && (s = this._$AH[o]), a ||= !w(s) || s !== this._$AH[o], s === j ? e = j : e !== j && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === j ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, be = class extends I {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === j ? void 0 : e;
	}
}, xe = class extends I {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== j);
	}
}, Se = class extends I {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = P(this, e, t, 0) ?? j) === A) return;
		let n = this._$AH, r = e === j && n !== j || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== j && (n === j || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, Ce = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		P(this, e);
	}
};
(0, v.litHtmlPolyfillSupport)?.(N, F), (v.litHtmlVersions ??= []).push("3.3.3");
var we = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new F(t.insertBefore(C(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, L = globalThis, R = class extends _ {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = we(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return A;
	}
};
R._$litElement$ = !0, R.finalized = !0, L.litElementHydrateSupport?.({ LitElement: R }), (0, L.litElementPolyfillSupport)?.({ LitElement: R }), (L.litElementVersions ??= []).push("4.2.2");
// src/services/api.ts
var z = (e) => `entity_audit_log/${e}`;
function B(e) {
	let t = {};
	for (let [n, r] of Object.entries(e)) r === void 0 || r === "" || Array.isArray(r) && r.length === 0 || (t[n] = r);
	return t.range !== "custom" && (delete t.start_local, delete t.end_local), t;
}
var Te = class {
	constructor(e) {
		this.hass = e;
	}
	call(e, t = {}) {
		return this.hass().callWS({
			type: z(e),
			...t
		});
	}
	query(e, t, n, r, i) {
		return this.call("records/query", {
			filters: B(e),
			page: t,
			page_size: n,
			sort: r,
			descending: i
		});
	}
	get(e) {
		return this.call("records/get", { record_id: e });
	}
	related(e) {
		return this.call("records/related", { record_id: e });
	}
	overview(e) {
		return this.call("stats/overview", { filters: B(e) });
	}
	entities(e) {
		return this.call("stats/entities", { filters: B(e) });
	}
	users(e) {
		return this.call("stats/users", { filters: B(e) });
	}
	storage() {
		return this.call("stats/storage");
	}
	filterOptions() {
		return this.call("filters/get");
	}
	config() {
		return this.call("config/get");
	}
	updateConfig(e) {
		return this.call("config/update", { changes: e });
	}
	exportUrl(e, t) {
		return this.call("export", {
			format: e,
			filters: B(t)
		});
	}
	cleanup() {
		return this.call("maintenance/cleanup");
	}
	integrity() {
		return this.call("maintenance/integrity");
	}
	clear() {
		return this.call("maintenance/clear", { confirm: "DELETE" });
	}
	subscribe(e) {
		return this.hass().connection.subscribeMessage(e, { type: z("subscribe") });
	}
};
async function V(e, t, n) {
	let { url: r } = await e.exportUrl(t, n), i = document.createElement("a");
	i.href = r, i.download = "", i.rel = "noopener", document.body.appendChild(i), i.click(), i.remove();
}
// src/services/prefs.ts
var Ee = "entity_audit_log.prefs", De = {
	tab: "overview",
	view: "",
	pageSize: 50,
	hiddenColumns: []
};
function Oe() {
	try {
		return {
			...De,
			...JSON.parse(localStorage.getItem(Ee) ?? "{}")
		};
	} catch {
		return { ...De };
	}
}
function ke(e) {
	try {
		localStorage.setItem(Ee, JSON.stringify(e));
	} catch {}
}
// src/styles/shared.ts
var H = o`
  * { box-sizing: border-box; }
  button, input, select, textarea { font: inherit; color: inherit; }
  ha-icon, ha-state-icon { --mdc-icon-size: 18px; vertical-align: middle; flex: none; }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    min-height: 36px; padding: 6px 12px; cursor: pointer;
    background: var(--card-background-color); color: var(--primary-text-color);
    border: 1px solid var(--divider-color); border-radius: 8px;
  }
  .btn:hover:not(:disabled) { border-color: var(--primary-color); }
  .btn:disabled { opacity: 0.45; cursor: default; }
  .btn.primary { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .btn.danger { color: var(--error-color); border-color: var(--error-color); }
  .btn[aria-pressed="true"] { border-color: var(--primary-color); color: var(--primary-color); }
  .link { background: none; border: 0; padding: 0; color: var(--primary-color); cursor: pointer; text-align: left; }
  :focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .field {
    min-height: 36px; padding: 6px 10px; max-width: 100%;
    background: var(--card-background-color); color: var(--primary-text-color);
    border: 1px solid var(--divider-color); border-radius: 8px;
  }
  .card {
    background: var(--card-background-color); border: 1px solid var(--divider-color);
    border-radius: var(--ha-card-border-radius, 12px); min-width: 0;
  }
  .muted { color: var(--secondary-text-color); font-size: 0.875em; }
  .row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .spacer { flex: 1; }
  .notice { padding: 32px 16px; text-align: center; color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  .banner {
    display: flex; align-items: center; gap: 8px; width: 100%; justify-content: center; padding: 8px;
    border: 1px solid var(--info-color, var(--primary-color)); border-radius: 8px;
    background: var(--card-background-color); cursor: pointer;
  }
  .badge { display: inline-flex; align-items: center; gap: 4px; font-size: 0.9em; white-space: nowrap; }
  .badge ha-icon { --mdc-icon-size: 16px; color: var(--badge-color, var(--secondary-text-color)); }
  .badge.confirmed { --badge-color: var(--success-color, #43a047); }
  .badge.pending { --badge-color: var(--info-color, #039be5); }
  .badge.unconfirmed { --badge-color: var(--warning-color, #ffa600); }
  .badge.failed { --badge-color: var(--error-color, #db4437); }
  .badge.user { --badge-color: var(--primary-color); }
  .badge.automation, .badge.script { --badge-color: var(--accent-color, var(--primary-color)); }
  .inferred { border-bottom: 1px dashed var(--secondary-text-color); }
`, Ae = [
	"user",
	"automation",
	"script",
	"api",
	"device",
	"system",
	"unknown"
], je = [
	"pending",
	"confirmed",
	"unconfirmed",
	"no_change",
	"failed",
	"observed"
], Me = [
	"verified",
	"inferred",
	"unknown"
], Ne = [
	25,
	50,
	100
], U = "—";
function W(e) {
	let t = e.replace(/_/g, " ");
	return t.charAt(0).toUpperCase() + t.slice(1);
}
function Pe(e, t, n) {
	return t ? e.maybe(`property_by_domain.${n}.${t}`) ?? e.maybe(`property.${t}`) ?? W(t) : "";
}
var Fe = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z)$/, Ie = /* @__PURE__ */ new Set([
	"input_text",
	"text",
	"select",
	"input_select",
	"sensor",
	"input_datetime"
]);
function Le(e, t, n, r, i) {
	if (r == null || r === "") return U;
	if (r === "**REDACTED**") return e("value.redacted");
	let a = n.property;
	if (typeof r == "boolean") return e(r ? "value.on" : "value.off");
	if (a === "brightness" && typeof r == "number") return `${r > 0 ? Math.max(1, Math.round(r / 255 * 100)) : 0}%`;
	if (a === "volume_level" && typeof r == "number") return `${Math.round(r * 100)}%`;
	if (typeof r == "number" || typeof r == "string" && n.unit !== null && /^-?\d+(\.\d+)?$/.test(r)) {
		let t = new Intl.NumberFormat(e.language, { maximumFractionDigits: 2 }).format(Number(r));
		return n.unit ? /^[°%]/.test(n.unit) ? `${t}${n.unit}` : `${t} ${n.unit}` : t;
	}
	if (Array.isArray(r)) return r.map((e) => String(e)).join(", ");
	if (typeof r == "object") return JSON.stringify(r);
	let o = String(r);
	return Fe.test(o) ? G(t, e, Date.parse(o) / 1e3, "datetime") : Ie.has(i ?? "") && a === "state" ? o : a === "state" || a === "hvac_mode" || a === "execution" ? e.maybe(`state.${o}`) ?? (/^[a-z_]+$/.test(o) ? W(o) : o) : o;
}
function Re(e) {
	return e?.locale?.time_zone === "local" ? void 0 : e?.config?.time_zone;
}
function G(e, t, n, r = "datetime") {
	if (n == null) return U;
	let i = {
		hour: "2-digit",
		minute: "2-digit",
		second: "2-digit"
	}, a = {
		year: "numeric",
		month: "numeric",
		day: "numeric"
	}, o = {
		time: i,
		datetime: {
			...a,
			...i
		},
		date: {
			weekday: "long",
			day: "numeric",
			month: "long",
			year: "numeric"
		},
		precise: {
			...a,
			...i,
			fractionalSecondDigits: 3
		},
		hour: { hour: "2-digit" },
		day: {
			day: "numeric",
			month: "numeric"
		}
	}[r], s = e?.locale?.time_format;
	return (s === "12" || s === "24") && (o.hourCycle = s === "12" ? "h12" : "h23"), new Intl.DateTimeFormat(t.language, {
		...o,
		timeZone: Re(e)
	}).format(n * 1e3);
}
function ze(e, t, n) {
	let r = (n) => G(e, t, n, "date"), i = Date.now() / 1e3, a = r(n);
	return a === r(i) ? `${t("range.today")}, ${a}` : a === r(i - 86400) ? `${t("range.yesterday")}, ${a}` : a;
}
function K(e) {
	return e.changes.find((t) => t.property === e.property) ?? e.changes[0];
}
function q(e, t, n, r) {
	let i = n.service_domain ? `${n.service_domain}.${n.service_name}` : "";
	if (n.kind === "system") {
		let t = e(`marker.${String(n.metadata?.marker ?? "unknown")}`, { total: n.metadata?.total });
		return {
			label: t,
			previous: U,
			next: U,
			note: "",
			requested: "",
			summary: t
		};
	}
	if (!r) return {
		label: i,
		previous: U,
		next: U,
		note: "",
		requested: "",
		summary: i
	};
	let a = Pe(e, r.property, n.domain);
	if (r.property === "execution") {
		let t = r.has_observed ? e("value.executed") : e("value.execution_requested");
		return {
			label: a,
			previous: U,
			next: t,
			note: "",
			requested: "",
			summary: t
		};
	}
	let o = (i) => Le(e, t, r, i, n.domain), s = o(r.previous), c = r.has_requested ? o(r.requested) : "", l = U, u = "";
	if (r.has_observed ? (l = o(r.observed), r.has_requested && c !== l && (u = "differs")) : r.has_requested && (l = c, u = "requested"), !r.has_observed && !r.has_requested) return {
		label: a,
		previous: s,
		next: l,
		note: u,
		requested: c,
		summary: i || `${a}: ${s}`
	};
	let d = `${a}: ${s} → ${l}`;
	return u === "requested" && (d += ` (${e("value.requested")})`), u === "differs" && (d += ` (${e("value.requested")} ${c})`), {
		label: a,
		previous: s,
		next: l,
		note: u,
		requested: c,
		summary: d
	};
}
function J(e, t) {
	return t.actor ?? t.username ?? t.source_name ?? e(`source.${t.source_type}`);
}
function Y(e, t) {
	return t.entity_name ? t.entity_name : t.service_domain ? `${t.service_domain}.${t.service_name}` : t.kind === "system" ? "Entity Audit Log" : e("value.no_entity");
}
var Be = {
	alarm_control_panel: "mdi:shield-home",
	automation: "mdi:robot",
	button: "mdi:gesture-tap-button",
	climate: "mdi:thermostat",
	cover: "mdi:window-shutter",
	fan: "mdi:fan",
	humidifier: "mdi:air-humidifier",
	input_boolean: "mdi:toggle-switch-outline",
	input_datetime: "mdi:calendar-clock",
	input_number: "mdi:ray-vertex",
	input_select: "mdi:format-list-bulleted",
	input_text: "mdi:form-textbox",
	light: "mdi:lightbulb",
	lock: "mdi:lock",
	media_player: "mdi:cast",
	number: "mdi:ray-vertex",
	remote: "mdi:remote",
	scene: "mdi:palette",
	script: "mdi:script-text",
	select: "mdi:format-list-bulleted",
	switch: "mdi:toggle-switch",
	vacuum: "mdi:robot-vacuum",
	valve: "mdi:valve",
	water_heater: "mdi:water-boiler"
}, Ve = (e) => Be[e ?? ""] ?? "mdi:cube-outline", He = {
	user: "mdi:account",
	automation: "mdi:robot",
	script: "mdi:script-text",
	api: "mdi:api",
	device: "mdi:chip",
	system: "mdi:cog",
	unknown: "mdi:help-circle-outline"
}, Ue = {
	confirmed: "mdi:check-circle",
	pending: "mdi:clock-outline",
	unconfirmed: "mdi:alert",
	no_change: "mdi:minus-circle-outline",
	failed: "mdi:close-circle",
	observed: "mdi:eye-outline"
};
function We(e) {
	return e < 1048576 ? `${Math.round(e / 1024)} KB` : `${(e / 1024 / 1024).toFixed(1)} MB`;
}
// src/services/i18n.ts
var X = {
	en: {
		title: "Audit Log",
		subtitle: "Monitor entity changes and user activity",
		live: {
			on: "Live",
			off: "Not live"
		},
		tab: {
			overview: "Overview",
			activity: "Activity",
			entities: "Entities",
			users: "Users",
			settings: "Settings"
		},
		summary: {
			actions: "Actions today",
			users: "Active users",
			automations: "Automations",
			unconfirmed: "Unconfirmed"
		},
		common: {
			loading: "Loading…",
			error: "Something went wrong",
			retry: "Try again",
			close: "Close",
			cancel: "Cancel",
			confirm: "Confirm",
			add: "Add",
			menu: "Menu",
			admin_only: "The audit log is available to administrators only.",
			type_to_confirm: "Type {phrase} to confirm"
		},
		empty: {
			records: "No audit records",
			hint: "Change the filters or date range. History starts when the integration was installed.",
			users: "No user activity recorded yet"
		},
		range: {
			today: "Today",
			yesterday: "Yesterday",
			"7d": "Last 7 days",
			"30d": "Last 30 days",
			all: "All time",
			custom: "Custom range"
		},
		filter: {
			search: "Search audit records…",
			filters: "Filters",
			range: "Date range",
			from: "From",
			to: "To",
			user: "User",
			entity: "Entity",
			area: "Area",
			domain: "Domain",
			source: "Source",
			more: "More filters",
			automation: "Automation",
			script: "Script",
			device: "Device",
			property: "Attribute",
			status: "Status",
			confidence: "Attribution",
			actor: "Actor",
			find: "Find…",
			none: "Nothing to choose",
			active: "Active filters",
			remove: "Remove {name}",
			clear: "Clear all filters"
		},
		activity: {
			table: "Table",
			timeline: "Timeline",
			columns: "Columns",
			export: "Export",
			export_filtered: "Filtered results ({format})",
			export_all: "Export all records ({format})",
			refresh: "Refresh",
			new_records: "{count} new records available – show"
		},
		column: {
			time: "Time",
			actor: "Actor",
			source: "Source",
			entity: "Entity",
			property: "Property",
			previous: "Previous",
			new: "New",
			status: "Status",
			details: "Details"
		},
		page: {
			showing: "Showing {from}–{to} of {total}",
			size: "Records per page",
			first: "First page",
			previous: "Previous page",
			next: "Next page",
			last: "Last page"
		},
		source: {
			user: "User",
			automation: "Automation",
			script: "Script",
			api: "API",
			device: "Device",
			system: "System",
			unknown: "Unknown"
		},
		status: {
			pending: "Pending",
			confirmed: "Confirmed",
			unconfirmed: "Unconfirmed",
			no_change: "No change",
			failed: "Failed",
			observed: "Observed change"
		},
		confidence: {
			verified: "Verified",
			inferred: "Inferred",
			unknown: "Unknown"
		},
		confidence_help: {
			verified: "Attribution comes directly from Home Assistant context data.",
			inferred: "Part of this record is a deduction, not proof. See the evidence below.",
			unknown: "Home Assistant did not provide enough information to say who caused this."
		},
		evidence: {
			context_user: "The context carries this user's ID.",
			automation_context: "Ran in the context of automation “{automation}”.",
			automation_run_by_user: "A user manually triggered automation “{automation}”.",
			triggered_by_change_from: "The automation was set off by a change made by {user}. The user did not necessarily intend this action.",
			script_context: "Ran in the context of script “{script}”.",
			script_running: "Script “{script}” was running in this context.",
			inherited_from_parent: "Inherited from the parent context.",
			parent_not_observed: "A parent context exists but its origin was not observed.",
			no_originating_context: "The change arrived without a user or parent context.",
			execution_event: "Home Assistant reported that the run started.",
			confirmed_by_context: "The state change carried the same context as the request.",
			confirmed_by_parent_context: "The state change's parent context is the request.",
			heuristic_confirmation: "Matched by value and timing only: this was the sole pending request for this value.",
			competing_commands: "Several requests could explain this change, so none was credited.",
			context_retained_value_differs: "The entity still held an earlier request's context, but the value contradicts that request.",
			state_written_without_service_call: "The state was written under this user without any service call, as the REST API does.",
			side_effect_of_call: "Changed as a side effect of {service}, which targeted something else.",
			device_entity_without_context: "The entity belongs to a device ({integration}) and the change had no context. Enabled by your classification setting."
		},
		detail: {
			initiated_by: "Initiated by",
			source: "Source",
			mechanism: "Executed via",
			requested_at: "Requested at",
			confirmed_at: "Confirmed at",
			time: "Recorded at",
			status: "Execution status",
			attribution: "Attribution",
			area: "Area",
			device: "Device",
			entity_id: "Entity ID",
			service: "Service",
			requested_value: "Requested value",
			previous_value: "Previous value",
			observed_value: "Observed value",
			all_changes: "All changes",
			evidence: "Attribution evidence",
			heuristic_explanation: "The confirmation was inferred: the device reported the requested value later, without the original context.",
			unconfirmed_explanation: "No matching change was observed in time. This does not prove the command failed.",
			no_effect: "This action has no observable state, so it cannot be confirmed.",
			open_entity: "Open entity",
			entity_history: "All history for entity",
			actor_history: "All actions by actor",
			related: "Related events",
			no_related: "No related events",
			technical: "Technical details",
			record_id: "Record ID",
			context_id: "Context ID",
			parent_id: "Parent context ID",
			correlation_id: "Correlation ID",
			service_data: "Sanitized service data",
			raw: "Full sanitized record",
			copy: "Copy technical details",
			copied: "Copied"
		},
		value: {
			on: "On",
			off: "Off",
			redacted: "Hidden",
			requested: "requested",
			requested_title: "Requested",
			observed_title: "Observed",
			executed: "Executed",
			execution_requested: "Run requested",
			nothing_requested: "Nothing requested",
			not_observed: "Not observed",
			no_entity: "No entity",
			more_changes: "+{count} more",
			via: "via {name}"
		},
		marker: {
			records_dropped: "{total} records were lost because the queue was full",
			rate_limited: "{total} records withheld by rate protection",
			history_cleared: "Audit history cleared ({total} records)"
		},
		overview: {
			total: "Total actions",
			user_actions: "User actions",
			automation_actions: "Automation actions",
			users: "Unique active users",
			unconfirmed: "Unconfirmed commands",
			unknown: "Unknown-origin changes",
			activity_over_time: "Activity over time",
			per_hour: "Records per hour (peak {max})",
			per_day: "Records per day (peak {max})",
			top_entities: "Most frequently controlled entities",
			recent: "Recent activity"
		},
		entities: {
			by_domain: "By domain",
			by_area: "By area",
			no_area: "No area",
			count: "Records: {count}"
		},
		users: {
			total: "Total actions: {count}",
			last: "Most recent activity",
			history: "Activity history"
		},
		settings: {
			section: {
				general: "General",
				sources: "Event sources",
				filtering: "Entity filtering",
				storage: "Storage",
				advanced: "Advanced",
				maintenance: "Maintenance"
			},
			save: "Save",
			saved: "Settings saved",
			unsaved: "Unsaved changes",
			cleanup: "Run retention cleanup",
			cleanup_done: "Cleanup removed {count} records",
			integrity: "Check database integrity",
			integrity_done: "Integrity check: {result}",
			clear: "Clear audit history",
			clear_warning: "All audit records will be permanently deleted. This cannot be undone.",
			cleared: "Deleted {count} records",
			version: "Entity Audit Log {version}",
			field: {
				enabled: "Enable auditing",
				live_updates: "Live updates",
				default_view: "Default Activity view",
				default_range: "Default date range",
				audit_user: "User actions",
				audit_automation: "Automation actions",
				audit_script: "Script actions",
				audit_api: "Direct API state writes",
				audit_device: "Device-originated changes",
				audit_unknown: "Changes of unknown origin",
				audit_system: "System account actions",
				classify_device_changes: "Label context-less changes of device entities as Device (inferred)",
				noise_filtering: "Default noise filtering",
				record_read_only_calls: "Record read-only service calls (list, get)",
				restrict_to_included: "Audit only included domains and entities",
				included_domains: "Included domains",
				excluded_domains: "Excluded domains",
				included_entities: "Included entities",
				excluded_entities: "Excluded entities",
				included_attributes: "Included attributes",
				excluded_attributes: "Excluded attributes",
				record_text_values: "Store values of text entities",
				retention_days: "Retention (days)",
				max_db_size_mb: "Maximum database size (MB)",
				correlation_window: "Correlation timeout (seconds)",
				heuristic_correlation: "Heuristic correlation (marked as inferred)",
				queue_limit: "Event queue limit",
				rate_limit_per_minute: "Non-user records per entity per minute",
				duplicate_window: "Duplicate suppression window (seconds, 0 = off)",
				max_payload_bytes: "Maximum service data size (bytes)",
				debug_logging: "Debug logging"
			}
		},
		storage: {
			size: "Database size",
			records: "Total records",
			oldest: "Oldest record",
			latest: "Latest record",
			last_cleanup: "Last retention cleanup",
			size_cleanup: "Last size-limit cleanup",
			health: "Database health",
			healthy: "Healthy",
			unhealthy: "Problem:",
			integrity: "Last integrity check",
			queue: "Write queue",
			dropped: "Dropped records (total)",
			rate_limited: "Rate-limited since start",
			duplicates: "Duplicates suppressed since start",
			errors: "Processing errors since start",
			pending: "Pending commands",
			schema: "Schema version"
		},
		property: {
			state: "State",
			execution: "Execution",
			temperature: "Target temperature",
			target_temp_high: "Upper target temperature",
			target_temp_low: "Lower target temperature",
			current_temperature: "Current temperature",
			preset_mode: "Preset",
			fan_mode: "Fan mode",
			swing_mode: "Swing mode",
			swing_horizontal_mode: "Horizontal swing",
			humidity: "Target humidity",
			brightness: "Brightness",
			color_temp_kelvin: "Color temperature",
			rgb_color: "Color",
			effect: "Effect",
			current_position: "Position",
			current_tilt_position: "Tilt position",
			percentage: "Speed",
			direction: "Direction",
			oscillating: "Oscillation",
			operation_mode: "Operating mode",
			away_mode: "Away mode",
			mode: "Mode",
			volume_level: "Volume",
			is_volume_muted: "Muted",
			source: "Source",
			sound_mode: "Sound mode",
			fan_speed: "Suction power"
		},
		property_by_domain: {
			climate: { state: "HVAC mode" },
			lock: { state: "Lock" },
			number: { state: "Value" },
			input_number: { state: "Value" },
			select: { state: "Option" },
			input_select: { state: "Option" },
			input_text: { state: "Value" },
			input_datetime: { state: "Date and time" },
			media_player: { state: "Playback" },
			water_heater: { state: "Operating mode" },
			button: { state: "Pressed" },
			scene: { state: "Activated" }
		},
		state: {
			on: "On",
			off: "Off",
			heat: "Heat",
			cool: "Cool",
			auto: "Auto",
			heat_cool: "Heat/Cool",
			dry: "Dry",
			fan_only: "Fan only",
			open: "Open",
			closed: "Closed",
			opening: "Opening",
			closing: "Closing",
			locked: "Locked",
			unlocked: "Unlocked",
			locking: "Locking",
			unlocking: "Unlocking",
			jammed: "Jammed",
			playing: "Playing",
			paused: "Paused",
			idle: "Idle",
			standby: "Standby",
			cleaning: "Cleaning",
			docked: "Docked",
			returning: "Returning",
			mowing: "Mowing",
			disarmed: "Disarmed",
			armed_away: "Armed away",
			armed_home: "Armed home",
			armed_night: "Armed night",
			armed_vacation: "Armed vacation",
			armed_custom_bypass: "Armed custom",
			arming: "Arming",
			triggered: "Triggered",
			pending: "Pending",
			unavailable: "Unavailable",
			unknown: "Unknown",
			started: "Executed"
		},
		domain: {
			alarm_control_panel: "Alarm",
			automation: "Automation",
			button: "Button",
			climate: "Climate",
			cover: "Cover",
			fan: "Fan",
			humidifier: "Humidifier",
			input_boolean: "Input boolean",
			input_button: "Input button",
			input_datetime: "Input datetime",
			input_number: "Input number",
			input_select: "Input select",
			input_text: "Input text",
			light: "Light",
			lock: "Lock",
			media_player: "Media player",
			number: "Number",
			remote: "Remote",
			scene: "Scene",
			script: "Script",
			select: "Select",
			sensor: "Sensor",
			switch: "Switch",
			vacuum: "Vacuum",
			valve: "Valve",
			water_heater: "Water heater"
		}
	},
	cs: {
		title: "Audit Log",
		subtitle: "Přehled změn entit a aktivity uživatelů",
		live: {
			on: "Živě",
			off: "Bez živých dat"
		},
		tab: {
			overview: "Přehled",
			activity: "Aktivita",
			entities: "Entity",
			users: "Uživatelé",
			settings: "Nastavení"
		},
		summary: {
			actions: "Akce dnes",
			users: "Aktivní uživatelé",
			automations: "Automatizace",
			unconfirmed: "Nepotvrzené"
		},
		common: {
			loading: "Načítání…",
			error: "Něco se nepovedlo",
			retry: "Zkusit znovu",
			close: "Zavřít",
			cancel: "Zrušit",
			confirm: "Potvrdit",
			add: "Přidat",
			menu: "Nabídka",
			admin_only: "Audit log je dostupný pouze správcům.",
			type_to_confirm: "Pro potvrzení napište {phrase}"
		},
		empty: {
			records: "Žádné záznamy",
			hint: "Upravte filtry nebo období. Historie začíná instalací integrace.",
			users: "Zatím žádná aktivita uživatelů"
		},
		range: {
			today: "Dnes",
			yesterday: "Včera",
			"7d": "Posledních 7 dní",
			"30d": "Posledních 30 dní",
			all: "Celá historie",
			custom: "Vlastní období"
		},
		filter: {
			search: "Hledat v záznamech…",
			filters: "Filtry",
			range: "Období",
			from: "Od",
			to: "Do",
			user: "Uživatel",
			entity: "Entita",
			area: "Oblast",
			domain: "Doména",
			source: "Zdroj",
			more: "Další filtry",
			automation: "Automatizace",
			script: "Skript",
			device: "Zařízení",
			property: "Atribut",
			status: "Stav provedení",
			confidence: "Přiřazení",
			actor: "Původce",
			find: "Najít…",
			none: "Nic k výběru",
			active: "Aktivní filtry",
			remove: "Odebrat {name}",
			clear: "Zrušit všechny filtry"
		},
		activity: {
			table: "Tabulka",
			timeline: "Časová osa",
			columns: "Sloupce",
			export: "Export",
			export_filtered: "Filtrované výsledky ({format})",
			export_all: "Exportovat vše ({format})",
			refresh: "Obnovit",
			new_records: "Nové záznamy: {count} – zobrazit"
		},
		column: {
			time: "Čas",
			actor: "Původce",
			source: "Zdroj",
			entity: "Entita",
			property: "Vlastnost",
			previous: "Předtím",
			new: "Nově",
			status: "Stav",
			details: "Detail"
		},
		page: {
			showing: "Zobrazeno {from}–{to} z {total}",
			size: "Záznamů na stránku",
			first: "První strana",
			previous: "Předchozí strana",
			next: "Další strana",
			last: "Poslední strana"
		},
		source: {
			user: "Uživatel",
			automation: "Automatizace",
			script: "Skript",
			api: "API",
			device: "Zařízení",
			system: "Systém",
			unknown: "Neznámý"
		},
		status: {
			pending: "Čeká",
			confirmed: "Potvrzeno",
			unconfirmed: "Nepotvrzeno",
			no_change: "Beze změny",
			failed: "Selhalo",
			observed: "Zjištěná změna"
		},
		confidence: {
			verified: "Ověřeno",
			inferred: "Odvozeno",
			unknown: "Neznámé"
		},
		confidence_help: {
			verified: "Přiřazení vychází přímo z kontextových dat Home Assistant.",
			inferred: "Část tohoto záznamu je úsudek, nikoli důkaz. Viz podklady níže.",
			unknown: "Home Assistant neposkytl dost informací, aby bylo možné určit původce."
		},
		evidence: {
			context_user: "Kontext obsahuje ID tohoto uživatele.",
			automation_context: "Proběhlo v kontextu automatizace „{automation}“.",
			automation_run_by_user: "Uživatel ručně spustil automatizaci „{automation}“.",
			triggered_by_change_from: "Automatizaci vyvolala změna od uživatele {user}. Uživatel tuto akci nemusel zamýšlet.",
			script_context: "Proběhlo v kontextu skriptu „{script}“.",
			script_running: "V tomto kontextu běžel skript „{script}“.",
			inherited_from_parent: "Převzato z nadřazeného kontextu.",
			parent_not_observed: "Nadřazený kontext existuje, ale jeho původ nebyl zachycen.",
			no_originating_context: "Změna přišla bez uživatele i nadřazeného kontextu.",
			execution_event: "Home Assistant ohlásil spuštění.",
			confirmed_by_context: "Změna stavu měla stejný kontext jako požadavek.",
			confirmed_by_parent_context: "Nadřazeným kontextem změny je tento požadavek.",
			heuristic_confirmation: "Spárováno jen podle hodnoty a času: šlo o jediný čekající požadavek na tuto hodnotu.",
			competing_commands: "Změnu mohlo způsobit více požadavků, proto nebyla připsána žádnému.",
			context_retained_value_differs: "Entita ještě držela kontext dřívějšího požadavku, ale hodnota mu neodpovídá.",
			state_written_without_service_call: "Stav byl zapsán pod tímto uživatelem bez volání služby, jak to dělá REST API.",
			side_effect_of_call: "Změna je vedlejším účinkem {service}, které cílilo jinam.",
			device_entity_without_context: "Entita patří zařízení ({integration}) a změna neměla kontext. Zapnuto vaším nastavením klasifikace."
		},
		detail: {
			initiated_by: "Původce",
			source: "Zdroj",
			mechanism: "Provedeno přes",
			requested_at: "Požadováno",
			confirmed_at: "Potvrzeno",
			time: "Zaznamenáno",
			status: "Stav provedení",
			attribution: "Přiřazení",
			area: "Oblast",
			device: "Zařízení",
			entity_id: "ID entity",
			service: "Služba",
			requested_value: "Požadovaná hodnota",
			previous_value: "Předchozí hodnota",
			observed_value: "Zjištěná hodnota",
			all_changes: "Všechny změny",
			evidence: "Podklady pro přiřazení",
			heuristic_explanation: "Potvrzení je odvozené: zařízení ohlásilo požadovanou hodnotu později a bez původního kontextu.",
			unconfirmed_explanation: "Odpovídající změna nebyla včas zachycena. To neznamená, že příkaz selhal.",
			no_effect: "Tato akce nemá pozorovatelný stav, a nelze ji tedy potvrdit.",
			open_entity: "Otevřít entitu",
			entity_history: "Historie entity",
			actor_history: "Akce tohoto původce",
			related: "Související události",
			no_related: "Žádné související události",
			technical: "Technické údaje",
			record_id: "ID záznamu",
			context_id: "ID kontextu",
			parent_id: "ID nadřazeného kontextu",
			correlation_id: "Korelační ID",
			service_data: "Očištěná data služby",
			raw: "Celý očištěný záznam",
			copy: "Kopírovat technické údaje",
			copied: "Zkopírováno"
		},
		value: {
			on: "Zapnuto",
			off: "Vypnuto",
			redacted: "Skryto",
			requested: "požadováno",
			requested_title: "Požadováno",
			observed_title: "Zjištěno",
			executed: "Spuštěno",
			execution_requested: "Požadavek na spuštění",
			nothing_requested: "Nic nebylo požadováno",
			not_observed: "Nezjištěno",
			no_entity: "Bez entity",
			more_changes: "+{count} další",
			via: "přes {name}"
		},
		marker: {
			records_dropped: "Kvůli plné frontě se ztratilo záznamů: {total}",
			rate_limited: "Ochrana proti zahlcení vynechala záznamů: {total}",
			history_cleared: "Historie auditu smazána (záznamů: {total})"
		},
		overview: {
			total: "Akcí celkem",
			user_actions: "Akce uživatelů",
			automation_actions: "Akce automatizací",
			users: "Aktivních uživatelů",
			unconfirmed: "Nepotvrzené příkazy",
			unknown: "Změny neznámého původu",
			activity_over_time: "Aktivita v čase",
			per_hour: "Záznamů za hodinu (maximum {max})",
			per_day: "Záznamů za den (maximum {max})",
			top_entities: "Nejčastěji ovládané entity",
			recent: "Poslední aktivita"
		},
		entities: {
			by_domain: "Podle domény",
			by_area: "Podle oblasti",
			no_area: "Bez oblasti",
			count: "Záznamů: {count}"
		},
		users: {
			total: "Akcí celkem: {count}",
			last: "Poslední aktivita",
			history: "Historie aktivity"
		},
		settings: {
			section: {
				general: "Obecné",
				sources: "Zdroje událostí",
				filtering: "Filtrování entit",
				storage: "Úložiště",
				advanced: "Pokročilé",
				maintenance: "Údržba"
			},
			save: "Uložit",
			saved: "Nastavení uloženo",
			unsaved: "Neuložené změny",
			cleanup: "Spustit promazání",
			cleanup_done: "Promazáno záznamů: {count}",
			integrity: "Zkontrolovat databázi",
			integrity_done: "Kontrola integrity: {result}",
			clear: "Smazat historii auditu",
			clear_warning: "Všechny záznamy auditu budou trvale smazány. Akci nelze vrátit.",
			cleared: "Smazáno záznamů: {count}",
			version: "Entity Audit Log {version}",
			field: {
				enabled: "Zapnout auditování",
				live_updates: "Živé aktualizace",
				default_view: "Výchozí zobrazení aktivity",
				default_range: "Výchozí časové období",
				audit_user: "Akce uživatelů",
				audit_automation: "Akce automatizací",
				audit_script: "Akce skriptů",
				audit_api: "Přímé zápisy stavu přes API",
				audit_device: "Změny ze zařízení",
				audit_unknown: "Změny neznámého původu",
				audit_system: "Akce systémových účtů",
				classify_device_changes: "Označit změny entit zařízení bez kontextu jako Zařízení (odvozeno)",
				noise_filtering: "Výchozí filtrování šumu",
				record_read_only_calls: "Zaznamenávat služby, které jen čtou (list, get)",
				restrict_to_included: "Auditovat jen zahrnuté domény a entity",
				included_domains: "Zahrnuté domény",
				excluded_domains: "Vyloučené domény",
				included_entities: "Zahrnuté entity",
				excluded_entities: "Vyloučené entity",
				included_attributes: "Zahrnuté atributy",
				excluded_attributes: "Vyloučené atributy",
				record_text_values: "Ukládat hodnoty textových entit",
				retention_days: "Doba uchování (dny)",
				max_db_size_mb: "Maximální velikost databáze (MB)",
				correlation_window: "Časový limit korelace (sekundy)",
				heuristic_correlation: "Heuristická korelace (označená jako odvozená)",
				queue_limit: "Limit fronty událostí",
				rate_limit_per_minute: "Záznamů bez uživatele na entitu za minutu",
				duplicate_window: "Okno potlačení duplicit (sekundy, 0 = vypnuto)",
				max_payload_bytes: "Maximální velikost dat služby (bajty)",
				debug_logging: "Ladicí protokolování"
			}
		},
		storage: {
			size: "Velikost databáze",
			records: "Počet záznamů",
			oldest: "Nejstarší záznam",
			latest: "Nejnovější záznam",
			last_cleanup: "Poslední promazání",
			size_cleanup: "Poslední promazání kvůli velikosti",
			health: "Stav databáze",
			healthy: "V pořádku",
			unhealthy: "Problém:",
			integrity: "Poslední kontrola integrity",
			queue: "Zapisovací fronta",
			dropped: "Zahozené záznamy (celkem)",
			rate_limited: "Omezeno ochranou od startu",
			duplicates: "Potlačené duplicity od startu",
			errors: "Chyby zpracování od startu",
			pending: "Čekající příkazy",
			schema: "Verze schématu"
		},
		property: {
			state: "Stav",
			execution: "Spuštění",
			temperature: "Cílová teplota",
			target_temp_high: "Horní cílová teplota",
			target_temp_low: "Dolní cílová teplota",
			current_temperature: "Aktuální teplota",
			preset_mode: "Předvolba",
			fan_mode: "Režim ventilátoru",
			swing_mode: "Režim natáčení",
			swing_horizontal_mode: "Vodorovné natáčení",
			humidity: "Cílová vlhkost",
			brightness: "Jas",
			color_temp_kelvin: "Teplota barvy",
			rgb_color: "Barva",
			effect: "Efekt",
			current_position: "Poloha",
			current_tilt_position: "Náklon",
			percentage: "Rychlost",
			direction: "Směr",
			oscillating: "Oscilace",
			operation_mode: "Provozní režim",
			away_mode: "Režim nepřítomnosti",
			mode: "Režim",
			volume_level: "Hlasitost",
			is_volume_muted: "Ztlumeno",
			source: "Zdroj",
			sound_mode: "Zvukový režim",
			fan_speed: "Výkon sání"
		},
		property_by_domain: {
			climate: { state: "Režim topení/chlazení" },
			lock: { state: "Zámek" },
			number: { state: "Hodnota" },
			input_number: { state: "Hodnota" },
			select: { state: "Volba" },
			input_select: { state: "Volba" },
			input_text: { state: "Hodnota" },
			input_datetime: { state: "Datum a čas" },
			media_player: { state: "Přehrávání" },
			water_heater: { state: "Provozní režim" },
			button: { state: "Stisknuto" },
			scene: { state: "Aktivováno" }
		},
		state: {
			on: "Zapnuto",
			off: "Vypnuto",
			heat: "Topení",
			cool: "Chlazení",
			auto: "Auto",
			heat_cool: "Topení/chlazení",
			dry: "Odvlhčování",
			fan_only: "Pouze ventilátor",
			open: "Otevřeno",
			closed: "Zavřeno",
			opening: "Otevírá se",
			closing: "Zavírá se",
			locked: "Zamčeno",
			unlocked: "Odemčeno",
			locking: "Zamyká se",
			unlocking: "Odemyká se",
			jammed: "Zaseknuto",
			playing: "Přehrává",
			paused: "Pozastaveno",
			idle: "Nečinné",
			standby: "Pohotovost",
			cleaning: "Uklízí",
			docked: "V doku",
			returning: "Vrací se",
			mowing: "Seká",
			disarmed: "Odstřeženo",
			armed_away: "Zastřeženo (pryč)",
			armed_home: "Zastřeženo (doma)",
			armed_night: "Zastřeženo (noc)",
			armed_vacation: "Zastřeženo (dovolená)",
			armed_custom_bypass: "Zastřeženo (vlastní)",
			arming: "Zastřežuje se",
			triggered: "Poplach",
			pending: "Čeká",
			unavailable: "Nedostupné",
			unknown: "Neznámé",
			started: "Spuštěno"
		},
		domain: {
			alarm_control_panel: "Alarm",
			automation: "Automatizace",
			button: "Tlačítko",
			climate: "Klimatizace a topení",
			cover: "Rolety a vrata",
			fan: "Ventilátor",
			humidifier: "Zvlhčovač",
			input_boolean: "Pomocný přepínač",
			input_button: "Pomocné tlačítko",
			input_datetime: "Pomocné datum a čas",
			input_number: "Pomocné číslo",
			input_select: "Pomocný výběr",
			input_text: "Pomocný text",
			light: "Světlo",
			lock: "Zámek",
			media_player: "Přehrávač",
			number: "Číslo",
			remote: "Dálkové ovládání",
			scene: "Scéna",
			script: "Skript",
			select: "Výběr",
			sensor: "Senzor",
			switch: "Spínač",
			vacuum: "Vysavač",
			valve: "Ventil",
			water_heater: "Ohřívač vody"
		}
	}
};
function Ge(e, t) {
	let n = e;
	for (let e of t.split(".")) {
		if (typeof n != "object") return;
		n = n[e];
	}
	return typeof n == "string" ? n : void 0;
}
function Ke(e) {
	let t = (e ?? "en").split("-")[0], n = X[t] ?? X.en, r = (e) => Ge(n, e) ?? Ge(X.en, e), i = ((e, t = {}) => (r(e) ?? e).replace(/\{(\w+)\}/g, (e, n) => String(t[n] ?? "")));
	return i.maybe = r, i.language = X[t] ? e : "en", i;
}
// src/components/base.ts
var Z = class extends R {
	static {
		this.properties = { hass: { attribute: !1 } };
	}
	get t() {
		let e = this.hass?.locale?.language ?? this.hass?.language;
		return this.cached && e === this.cachedLanguage || (this.cachedLanguage = e, this.cached = Ke(e)), this.cached;
	}
	emit(e, t) {
		this.dispatchEvent(new CustomEvent(e, {
			detail: t,
			bubbles: !0,
			composed: !0
		}));
	}
	statusBadge(e) {
		if (e.kind === "system") return j;
		let t = e.confidence === "inferred";
		return k`<span class="badge ${e.status}">
      <ha-icon icon=${Ue[e.status]} aria-hidden="true"></ha-icon>
      <span>${this.t(`status.${e.status}`)}</span>
      ${t ? k`<span class="muted inferred">${this.t("confidence.inferred")}</span>` : j}
    </span>`;
	}
	sourceBadge(e) {
		return k`<span class="badge ${e.source_type}">
      <ha-icon icon=${He[e.source_type]} aria-hidden="true"></ha-icon>
      <span>${this.t(`source.${e.source_type}`)}</span>
    </span>`;
	}
	entityIcon(e, t) {
		let n = e ? this.hass?.states?.[e] : void 0;
		return n && customElements.get("ha-state-icon") ? k`<ha-state-icon .hass=${this.hass} .stateObj=${n} aria-hidden="true"></ha-state-icon>` : k`<ha-icon icon=${Ve(t)} aria-hidden="true"></ha-icon>`;
	}
}, qe = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			label: {},
			options: { attribute: !1 },
			selected: { attribute: !1 },
			open: { state: !0 },
			needle: { state: !0 }
		};
	}
	constructor() {
		super(), this.outside = (e) => {
			e.composedPath().includes(this) || (this.open = !1);
		}, this.label = "", this.options = [], this.selected = [], this.open = !1, this.needle = "";
	}
	static {
		this.styles = [H, o`
    :host { position: relative; display: inline-block; }
    .menu {
      position: absolute; z-index: 20; top: calc(100% + 4px); left: 0; width: 280px; max-width: 86vw;
      padding: 8px; box-shadow: 0 6px 24px rgba(0, 0, 0, 0.25);
    }
    .items { max-height: 260px; overflow: auto; margin-top: 6px; }
    label { display: flex; gap: 10px; align-items: center; padding: 8px 4px; cursor: pointer; overflow-wrap: anywhere; }
    input[type="search"] { width: 100%; }
    @media (max-width: 600px) {
      :host { position: static; }
      .menu { left: 12px; right: 12px; width: auto; max-width: none; top: auto; }
    }
  `];
	}
	connectedCallback() {
		super.connectedCallback(), document.addEventListener("pointerdown", this.outside);
	}
	disconnectedCallback() {
		document.removeEventListener("pointerdown", this.outside), super.disconnectedCallback();
	}
	toggle(e, t) {
		let n = t ? [...this.selected, e] : this.selected.filter((t) => t !== e);
		this.dispatchEvent(new CustomEvent("selection-changed", { detail: n }));
	}
	render() {
		let e = this.needle.toLocaleLowerCase(), t = this.options.filter((t) => !e || `${t.name} ${t.id}`.toLocaleLowerCase().includes(e)).slice(0, 200);
		return k`
      <button class="btn" aria-haspopup="true" aria-expanded=${this.open}
        aria-pressed=${this.selected.length > 0} @click=${() => this.open = !this.open}>
        ${this.label}${this.selected.length ? ` (${this.selected.length})` : ""}
        <ha-icon icon="mdi:chevron-down" aria-hidden="true"></ha-icon>
      </button>
      ${this.open ? k`
        <div class="card menu" @keydown=${(e) => e.key === "Escape" && (this.open = !1)}>
          ${this.options.length > 8 ? k`<input class="field" type="search" aria-label=${this.t("filter.find")}
            placeholder=${this.t("filter.find")} .value=${this.needle}
            @input=${(e) => this.needle = e.target.value} />` : j}
          <div class="items">
            ${t.length ? t.map((e) => k`
              <label><input type="checkbox" .checked=${this.selected.includes(e.id)}
                @change=${(t) => this.toggle(e.id, t.target.checked)} />
                <span>${e.name}</span></label>`) : k`<div class="muted">${this.t("filter.none")}</div>`}
          </div>
        </div>` : j}
    `;
	}
};
customElements.define("eal-multi-select", qe);
// src/components/filter-bar.ts
var Je = [
	["user_ids", "filter.user"],
	["entity_ids", "filter.entity"],
	["area_ids", "filter.area"],
	["domains", "filter.domain"],
	["source_types", "filter.source"]
], Ye = [
	["automation_ids", "filter.automation"],
	["script_ids", "filter.script"],
	["device_ids", "filter.device"],
	["properties", "filter.property"],
	["statuses", "filter.status"],
	["confidences", "filter.confidence"]
], Xe = [
	"today",
	"yesterday",
	"7d",
	"30d",
	"all",
	"custom"
], Ze = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			filters: { attribute: !1 },
			options: { attribute: !1 },
			compact: { type: Boolean },
			expanded: { state: !0 },
			more: { state: !0 }
		};
	}
	constructor() {
		super(), this.filters = {}, this.compact = !1, this.expanded = !1, this.more = !1;
	}
	static {
		this.styles = [H, o`
    :host { display: flex; flex-direction: column; gap: 8px; }
    .search { display: flex; gap: 8px; }
    .search input { flex: 1; min-width: 0; }
    .chip { min-height: 30px; padding: 2px 10px; border-radius: 16px; max-width: 100%; }
    .chip span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  `];
	}
	update_(e) {
		this.emit("filters-changed", {
			...this.filters,
			...e
		});
	}
	onSearch(e) {
		let t = e.target.value;
		window.clearTimeout(this.timer), this.timer = window.setTimeout(() => this.update_({ search: t }), 300);
	}
	choices(e) {
		let t = this.t, n = this.options, r = (e, n) => e.map((e) => ({
			id: e,
			name: t(`${n}.${e}`)
		}));
		switch (e) {
			case "user_ids": return n?.users ?? [];
			case "entity_ids": return n?.entities ?? [];
			case "area_ids": return n?.areas ?? [];
			case "domains": return (n?.domains ?? []).map((e) => ({
				id: e,
				name: t.maybe(`domain.${e}`) ?? W(e)
			}));
			case "source_types": return r(Ae, "source");
			case "automation_ids": return n?.automations ?? [];
			case "script_ids": return n?.scripts ?? [];
			case "device_ids": return n?.devices ?? [];
			case "properties": return (n?.properties ?? []).map((e) => ({
				id: e,
				name: Pe(t, e, null)
			}));
			case "statuses": return r(je, "status");
			case "confidences": return r(Me, "confidence");
			default: return [];
		}
	}
	select(e, t) {
		return k`<eal-multi-select .hass=${this.hass} .label=${this.t(t)} .options=${this.choices(e)}
      .selected=${this.filters[e] ?? []}
      @selection-changed=${(t) => this.update_({ [e]: t.detail })}></eal-multi-select>`;
	}
	chips() {
		let e = [], t = this.filters.range;
		if (t && t !== "all") {
			let n = this.t(`range.${t}`);
			t === "custom" && (n = `${this.filters.start_local ?? "…"} – ${this.filters.end_local ?? "…"}`), e.push({
				text: n,
				remove: () => this.update_({ range: "all" })
			});
		}
		for (let [t, n] of [
			...Je,
			...Ye,
			["actors", "filter.actor"]
		]) for (let r of this.filters[t] ?? []) {
			let i = this.choices(t).find((e) => e.id === r)?.name ?? r;
			e.push({
				text: `${this.t(n)}: ${i}`,
				remove: () => this.update_({ [t]: (this.filters[t] ?? []).filter((e) => e !== r) })
			});
		}
		return this.filters.search && e.push({
			text: `“${this.filters.search}”`,
			remove: () => this.update_({ search: "" })
		}), e.length ? k`<div class="row" role="list" aria-label=${this.t("filter.active")}>
      ${e.map((e) => k`<button class="btn chip" role="listitem" @click=${e.remove}
        aria-label=${this.t("filter.remove", { name: e.text })}>
        <span>${e.text}</span><ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>`)}
      <button class="link clear" @click=${() => this.emit("filters-changed", { range: "all" })}>
        ${this.t("filter.clear")}</button>
    </div>` : j;
	}
	dateInput(e, t) {
		return k`<label class="row muted">${this.t(t)}
      <input class="field" type="datetime-local" .value=${this.filters[e] ?? ""}
        @change=${(t) => this.update_({ [e]: t.target.value })} /></label>`;
	}
	render() {
		let e = !this.compact || this.expanded;
		return k`
      <div class="search">
        <input class="field" type="search" maxlength="200" aria-label=${this.t("filter.search")}
          placeholder=${this.t("filter.search")} .value=${this.filters.search ?? ""} @input=${this.onSearch} />
        ${this.compact ? k`<button class="btn toggle" aria-expanded=${this.expanded}
          @click=${() => this.expanded = !this.expanded}>
          <ha-icon icon="mdi:filter-variant" aria-hidden="true"></ha-icon>${this.t("filter.filters")}</button>` : j}
      </div>
      ${e ? k`<div class="row">
        <select class="field range" aria-label=${this.t("filter.range")}
          @change=${(e) => this.update_({ range: e.target.value })}>
          ${Xe.map((e) => k`<option value=${e} .selected=${(this.filters.range ?? "all") === e}>${this.t(`range.${e}`)}</option>`)}
        </select>
        ${Je.map(([e, t]) => this.select(e, t))}
        <button class="btn" aria-expanded=${this.more} @click=${() => this.more = !this.more}>${this.t("filter.more")}</button>
        ${this.more ? Ye.map(([e, t]) => this.select(e, t)) : j}
      </div>
      ${this.filters.range === "custom" ? k`<div class="row">
        ${this.dateInput("start_local", "filter.from")}${this.dateInput("end_local", "filter.to")}
        <span class="muted">${this.hass?.config?.time_zone}</span></div>` : j}` : j}
      ${this.chips()}
    `;
	}
};
customElements.define("eal-filter-bar", Ze);
// src/components/pagination.ts
var Qe = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			page: { type: Number },
			pageSize: { type: Number },
			total: { type: Number }
		};
	}
	static {
		this.styles = [H, o`:host { display: block; }`];
	}
	button(e, t, n, r) {
		return k`<button class="btn" aria-label=${this.t(n)} ?disabled=${r}
      @click=${() => this.emit("page-changed", e)}><ha-icon icon=${t} aria-hidden="true"></ha-icon></button>`;
	}
	render() {
		let e = Math.max(1, Math.ceil(this.total / this.pageSize)), t = this.total ? (this.page - 1) * this.pageSize + 1 : 0, n = Math.min(this.total, this.page * this.pageSize);
		return k`<div class="row">
      <span class="muted showing">${this.t("page.showing", {
			from: t,
			to: n,
			total: this.total
		})}</span>
      <span class="spacer"></span>
      <select class="field" aria-label=${this.t("page.size")}
        @change=${(e) => this.emit("page-size-changed", Number(e.target.value))}>
        ${Ne.map((e) => k`<option value=${e} .selected=${e === this.pageSize}>${e}</option>`)}
      </select>
      ${this.button(1, "mdi:page-first", "page.first", this.page <= 1)}
      ${this.button(this.page - 1, "mdi:chevron-left", "page.previous", this.page <= 1)}
      <span>${this.page} / ${e}</span>
      ${this.button(this.page + 1, "mdi:chevron-right", "page.next", this.page >= e)}
      ${this.button(e, "mdi:page-last", "page.last", this.page >= e)}
    </div>`;
	}
};
customElements.define("eal-pagination", Qe);
// src/components/record-list.ts
var $e = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			records: { attribute: !1 }
		};
	}
	constructor() {
		super(), this.records = [];
	}
	static {
		this.styles = [H, o`
    h3 { margin: 12px 4px 6px; font-size: 0.875rem; font-weight: 500; color: var(--secondary-text-color); }
    ul { list-style: none; margin: 0; padding: 0; overflow: hidden; }
    li + li { border-top: 1px solid var(--divider-color); }
    button.item {
      display: grid; grid-template-columns: 76px minmax(0, 1fr) auto; gap: 2px 12px; width: 100%;
      padding: 10px 14px; background: none; border: 0; text-align: left; cursor: pointer;
    }
    button.item:hover { background: var(--secondary-background-color); }
    .time { grid-row: span 3; font-variant-numeric: tabular-nums; }
    .name { font-weight: 500; display: flex; gap: 6px; align-items: center; min-width: 0; }
    .name span, .change { overflow-wrap: anywhere; }
    .status { grid-column: 3; grid-row: 1 / span 3; align-self: end; justify-self: end; }
    .who { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    @media (max-width: 600px) {
      button.item { grid-template-columns: minmax(0, 1fr); padding: 12px; }
      .time, .status { grid-column: 1; grid-row: auto; justify-self: start; }
    }
  `];
	}
	render() {
		let e = /* @__PURE__ */ new Map();
		for (let t of this.records) {
			let n = ze(this.hass, this.t, t.ts);
			e.set(n, [...e.get(n) ?? [], t]);
		}
		return k`${[...e].map(([e, t]) => k`
      <h3>${e}</h3>
      <ul class="card">${t.map((e) => {
			let t = q(this.t, this.hass, e, K(e)), n = e.changes.length - 1;
			return k`<li><button class="item" @click=${() => this.emit("record-selected", e)}>
          <span class="time">${G(this.hass, this.t, e.ts, "time")}</span>
          <span class="name">${this.entityIcon(e.entity_id, e.domain)}<span>${Y(this.t, e)}</span></span>
          <span class="change">${t.summary}${n > 0 ? k` <span class="muted">${this.t("value.more_changes", { count: n })}</span>` : j}</span>
          <span class="who"><span>${J(this.t, e)}</span>${this.sourceBadge(e)}</span>
          <span class="status">${this.statusBadge(e)}</span>
        </button></li>`;
		})}</ul>`)}`;
	}
};
customElements.define("eal-record-list", $e);
// src/components/record-table.ts
var et = [
	"time",
	"actor",
	"source",
	"entity",
	"property",
	"previous",
	"new",
	"status",
	"details"
], tt = /* @__PURE__ */ new Set([
	"time",
	"actor",
	"source",
	"entity",
	"property",
	"status"
]), nt = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			records: { attribute: !1 },
			hidden_: { attribute: !1 },
			sort: {},
			descending: { type: Boolean }
		};
	}
	constructor() {
		super(), this.records = [], this.hidden_ = [], this.sort = "time", this.descending = !0;
	}
	static {
		this.styles = [H, o`
    :host { display: block; }
    .wrap { overflow: auto; max-height: var(--table-height, 70vh); }
    table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    th, td { padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--divider-color); vertical-align: middle; }
    th { position: sticky; top: 0; background: var(--card-background-color); z-index: 1; font-weight: 500; white-space: nowrap; }
    th button { background: none; border: 0; padding: 0; cursor: pointer; font-weight: 500; }
    tr.record { cursor: pointer; }
    tr.record:hover { background: var(--secondary-background-color); }
    tr.day td { background: var(--secondary-background-color); color: var(--secondary-text-color); font-weight: 500; padding: 4px 10px; }
    td.time { white-space: nowrap; font-variant-numeric: tabular-nums; }
    .entity { display: flex; gap: 6px; align-items: center; }
    td { overflow-wrap: anywhere; }
    .icon { background: none; border: 0; cursor: pointer; padding: 6px; }
  `];
	}
	header(e) {
		let t = this.t(`column.${e}`);
		if (!tt.has(e)) return k`<th scope="col">${t}</th>`;
		let n = this.sort === e;
		return k`<th scope="col" aria-sort=${n ? this.descending ? "descending" : "ascending" : "none"}>
      <button @click=${() => this.emit("sort-changed", {
			sort: e,
			descending: n ? !this.descending : e === "time"
		})}>${t}${n ? this.descending ? " ▼" : " ▲" : ""}</button></th>`;
	}
	cell(e, t) {
		let n = q(this.t, this.hass, t, K(t));
		switch (e) {
			case "time": return k`<td class="time">${G(this.hass, this.t, t.ts, "time")}</td>`;
			case "actor": return k`<td>${J(this.t, t)}${t.source_name && t.source_name !== t.actor ? k`<div class="muted">${this.t("value.via", { name: t.source_name })}</div>` : j}</td>`;
			case "source": return k`<td>${this.sourceBadge(t)}</td>`;
			case "entity": return k`<td><span class="entity">${this.entityIcon(t.entity_id, t.domain)}<span>${Y(this.t, t)}</span></span></td>`;
			case "property": return k`<td>${n.label}${t.changes.length > 1 ? k` <span class="muted">${this.t("value.more_changes", { count: t.changes.length - 1 })}</span>` : j}</td>`;
			case "previous": return k`<td>${n.previous}</td>`;
			case "new": return k`<td>${n.next}${n.note === "requested" ? k`<div class="muted">${this.t("value.requested")}</div>` : n.note === "differs" ? k`<div class="muted">${this.t("value.requested")}: ${n.requested}</div>` : j}</td>`;
			case "status": return k`<td>${this.statusBadge(t)}</td>`;
			default: return k`<td><button class="icon" aria-label=${this.t("column.details")}
        @click=${(e) => {
				e.stopPropagation(), this.emit("record-selected", t);
			}}>
        <ha-icon icon="mdi:chevron-right" aria-hidden="true"></ha-icon></button></td>`;
		}
	}
	render() {
		let e = et.filter((e) => !this.hidden_.includes(e)), t = "", n = this.records.map((n) => {
			let r = this.sort === "time" ? ze(this.hass, this.t, n.ts) : "", i = r && r !== t;
			return t = r, k`${i ? k`<tr class="day"><td colspan=${e.length}>${r}</td></tr>` : j}
        <tr class="record" @click=${() => this.emit("record-selected", n)}>
          ${e.map((e) => this.cell(e, n))}</tr>`;
		});
		return k`<div class="card wrap"><table>
      <thead><tr>${e.map((e) => this.header(e))}</tr></thead>
      <tbody>${n}</tbody></table></div>`;
	}
};
customElements.define("eal-record-table", nt);
// src/views/data-view.ts
var Q = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			api: { attribute: !1 },
			version: { type: Number },
			data: { state: !0 },
			loading: { state: !0 },
			error: { state: !0 }
		};
	}
	constructor() {
		super(), this.sequence = 0, this.version = 0, this.loading = !1, this.error = "";
	}
	triggers() {
		return ["version"];
	}
	willUpdate(e) {
		(!this.hasUpdated || this.triggers().some((t) => e.has(t))) && this.load();
	}
	async load(e = !1) {
		let t = ++this.sequence;
		e || (this.loading = !0);
		try {
			let e = await this.fetch();
			if (t !== this.sequence) return;
			this.data = e, this.error = "";
		} catch (e) {
			if (t !== this.sequence) return;
			this.error = e?.message ?? String(e);
		}
		this.loading = !1;
	}
	state() {
		if (this.error) return k`<div class="notice error" role="alert">${this.t("common.error")}: ${this.error}
        <div><button class="btn retry" @click=${() => this.load()}>${this.t("common.retry")}</button></div></div>`;
		if (this.loading && !this.data) return k`<div class="notice loading" role="status">${this.t("common.loading")}</div>`;
	}
}, rt = 10, it = class extends Q {
	static {
		this.properties = {
			...Q.properties,
			filters: { attribute: !1 },
			prefs: { attribute: !1 },
			options: { attribute: !1 },
			compact: { type: Boolean },
			defaultView: {},
			page: { state: !0 },
			sort: { state: !0 },
			descending: { state: !0 },
			fresh: { state: !0 }
		};
	}
	constructor() {
		super(), this.newIds = /* @__PURE__ */ new Set(), this.atTop = () => !0, this.filters = {}, this.compact = !1, this.defaultView = "table", this.page = 1, this.sort = "time", this.descending = !0, this.fresh = 0;
	}
	static {
		this.styles = [H, o`
    :host { display: flex; flex-direction: column; gap: 10px; }
    .columns { position: relative; }
    .columns div { position: absolute; z-index: 15; right: 0; padding: 10px; min-width: 180px; }
    .columns label { display: flex; gap: 8px; padding: 4px 0; }
    summary.btn { list-style: none; }
  `];
	}
	triggers() {
		return [
			"version",
			"filters",
			"page",
			"sort",
			"descending",
			"pageSize"
		];
	}
	willUpdate(e) {
		if (this.hasUpdated && e.has("filters") && (this.page = 1), this.hasUpdated && e.has("prefs")) {
			let t = e.get("prefs");
			t && t.pageSize !== this.prefs.pageSize && (this.page = 1, this.updateComplete.then(() => this.load()));
		}
		super.willUpdate(e);
	}
	fetch() {
		return this.newIds.clear(), this.fresh = 0, this.api.query(this.filters, this.page, this.prefs.pageSize, this.sort, this.descending);
	}
	async live(e) {
		if (e.event !== "records" || this.page === 1 && this.sort === "time" && this.descending && this.atTop()) {
			await this.load(!0);
			return;
		}
		for (let t of e.created ?? []) this.newIds.add(t);
		this.fresh = this.newIds.size;
		let t = new Set(this.data?.records.map((e) => e.id)), n = (e.ids ?? []).filter((e) => t.has(e)).slice(0, rt);
		for (let e of n) {
			let { record: t } = await this.api.get(e);
			t && this.data && (this.data = {
				...this.data,
				records: this.data.records.map((n) => n.id === e ? t : n)
			});
		}
	}
	showNew() {
		this.page = 1, this.sort = "time", this.descending = !0, this.emit("scroll-top"), this.updateComplete.then(() => this.load());
	}
	setPrefs(e) {
		this.emit("prefs-changed", e);
	}
	async export_(e) {
		let [t, n] = e.split(":");
		try {
			await V(this.api, t, n === "all" ? {} : this.filters);
		} catch (e) {
			this.error = e?.message ?? String(e);
		}
	}
	render() {
		let e = this.t, t = this.prefs.view || this.defaultView, n = this.compact || t === "timeline", r = this.data?.records ?? [];
		return k`
      <eal-filter-bar .hass=${this.hass} .filters=${this.filters} .options=${this.options} ?compact=${this.compact}></eal-filter-bar>
      <div class="row">
        ${this.compact ? j : k`
          <button class="btn view-table" aria-pressed=${t === "table"} @click=${() => this.setPrefs({ view: "table" })}>${e("activity.table")}</button>
          <button class="btn view-timeline" aria-pressed=${t === "timeline"} @click=${() => this.setPrefs({ view: "timeline" })}>${e("activity.timeline")}</button>`}
        <span class="spacer"></span>
        ${n ? j : k`<details class="columns"><summary class="btn">${e("activity.columns")}</summary>
          <div class="card">${et.filter((e) => e !== "details").map((t) => k`<label>
            <input type="checkbox" .checked=${!this.prefs.hiddenColumns.includes(t)}
              @change=${(e) => this.setPrefs({ hiddenColumns: e.target.checked ? this.prefs.hiddenColumns.filter((e) => e !== t) : [...this.prefs.hiddenColumns, t] })} />${e(`column.${t}`)}</label>`)}</div></details>`}
        <select class="field export" aria-label=${e("activity.export")}
          @change=${(e) => {
			let t = e.target;
			t.value && this.export_(t.value), t.value = "";
		}}>
          <option value="">${e("activity.export")}…</option>
          <option value="csv:filtered">${e("activity.export_filtered", { format: "CSV" })}</option>
          <option value="json:filtered">${e("activity.export_filtered", { format: "JSON" })}</option>
          <option value="csv:all">${e("activity.export_all", { format: "CSV" })}</option>
          <option value="json:all">${e("activity.export_all", { format: "JSON" })}</option>
        </select>
        <button class="btn refresh" @click=${() => this.load()} ?disabled=${this.loading}>
          <ha-icon icon="mdi:refresh" aria-hidden="true"></ha-icon>${e("activity.refresh")}</button>
      </div>
      ${this.fresh ? k`<button class="banner new-records" @click=${this.showNew}>${e("activity.new_records", { count: this.fresh })}</button>` : j}
      ${this.loading && this.data ? k`<div class="muted" role="status">${e("common.loading")}</div>` : j}
      ${this.state() ?? (r.length === 0 ? k`<div class="card notice empty">${e("empty.records")}<div class="muted">${e("empty.hint")}</div></div>` : n ? k`<eal-record-list .hass=${this.hass} .records=${r}></eal-record-list>` : k`<eal-record-table .hass=${this.hass} .records=${r} .hidden_=${this.prefs.hiddenColumns}
              .sort=${this.sort} .descending=${this.descending}
              @sort-changed=${(e) => {
			this.sort = e.detail.sort, this.descending = e.detail.descending, this.page = 1;
		}}></eal-record-table>`)}
      <eal-pagination .hass=${this.hass} .page=${this.page} .pageSize=${this.prefs.pageSize} .total=${this.data?.total ?? 0}
        @page-changed=${(e) => {
			this.page = e.detail, this.emit("scroll-top");
		}}
        @page-size-changed=${(e) => this.setPrefs({ pageSize: e.detail })}></eal-pagination>
    `;
	}
};
customElements.define("eal-activity-view", it);
// src/views/entities-view.ts
var at = class extends Q {
	static {
		this.properties = {
			...Q.properties,
			group: { state: !0 },
			needle: { state: !0 }
		};
	}
	constructor() {
		super(), this.group = "domain", this.needle = "";
	}
	static {
		this.styles = [H, o`
    :host { display: flex; flex-direction: column; gap: 10px; }
    h3 { margin: 8px 4px 0; font-size: 0.9375rem; font-weight: 500; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 8px; }
    button.entity { display: flex; flex-direction: column; gap: 4px; padding: 12px; text-align: left; cursor: pointer; overflow-wrap: anywhere; }
    .title { display: flex; gap: 8px; align-items: center; font-weight: 500; }
    .search { flex: 1; min-width: 160px; }
  `];
	}
	async fetch() {
		return (await this.api.entities({})).entities;
	}
	render() {
		let e = this.t, t = this.needle.toLocaleLowerCase(), n = (this.data ?? []).filter((e) => !t || `${e.entity_name} ${e.entity_id} ${e.area_name ?? ""}`.toLocaleLowerCase().includes(t)), r = /* @__PURE__ */ new Map();
		for (let t of n) {
			let n = this.group === "area" ? t.area_name ?? e("entities.no_area") : e.maybe(`domain.${t.domain}`) ?? W(t.domain ?? "");
			r.set(n, [...r.get(n) ?? [], t]);
		}
		return k`
      <div class="row">
        <input class="field search" type="search" placeholder=${e("filter.find")} aria-label=${e("filter.find")}
          @input=${(e) => this.needle = e.target.value} />
        ${["domain", "area"].map((t) => k`<button class="btn" aria-pressed=${this.group === t}
          @click=${() => this.group = t}>${e(`entities.by_${t}`)}</button>`)}
      </div>
      ${this.state() ?? (n.length === 0 ? k`<div class="card notice empty">${e("empty.records")}</div>` : [...r].sort(([e], [t]) => e.localeCompare(t)).map(([t, n]) => k`
          <h3>${t}</h3><div class="grid">${n.map((t) => k`
            <button class="card entity" @click=${() => this.emit("show-activity", {
			range: "all",
			entity_ids: [t.entity_id]
		})}>
              <span class="title">${this.entityIcon(t.entity_id, t.domain)}<span>${t.entity_name}</span></span>
              <span class="muted">${t.entity_id}${t.area_name ? ` · ${t.area_name}` : ""}</span>
              <span>${q(e, this.hass, t, K(t)).summary}</span>
              <span class="muted">${J(e, t)} · ${G(this.hass, e, t.last_ts)} · ${e("entities.count", { count: t.count })}</span>
            </button>`)}</div>`))}
    `;
	}
};
customElements.define("eal-entities-view", at);
// src/components/bar-chart.ts
var ot = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			data: { attribute: !1 }
		};
	}
	static {
		this.styles = [H, o`
    .chart { display: flex; align-items: flex-end; gap: 2px; height: 140px; }
    .col { flex: 1; min-width: 0; height: 100%; display: flex; align-items: flex-end; }
    .bar { width: 100%; background: var(--primary-color); border-radius: 3px 3px 0 0; }
    .axis { display: flex; justify-content: space-between; margin-top: 4px; }
  `];
	}
	render() {
		let { buckets: e, unit: t } = this.data ?? {
			buckets: [],
			unit: "hour"
		};
		if (!e.length) return k`<div class="notice">${this.t("empty.records")}</div>`;
		let n = Math.max(1, ...e.map((e) => e.count)), r = (e) => G(this.hass, this.t, e, t === "hour" ? "hour" : "day");
		return k`
      <div class="muted">${this.t(`overview.per_${t}`, { max: n })}</div>
      <div class="chart" role="img" aria-label=${this.t("overview.activity_over_time")}>
        ${e.map((e) => k`<div class="col" title="${r(e.ts)}: ${e.count}">
          <div class="bar" style="height:${e.count ? Math.max(3, e.count / n * 100) : 0}%"></div></div>`)}
      </div>
      <div class="axis muted"><span>${r(e[0].ts)}</span>
        <span>${r(e[Math.floor(e.length / 2)].ts)}</span>
        <span>${r(e[e.length - 1].ts)}</span></div>`;
	}
};
customElements.define("eal-bar-chart", ot);
// src/views/overview-view.ts
var st = [
	[
		"total",
		"overview.total",
		{}
	],
	[
		"user_actions",
		"overview.user_actions",
		{ source_types: ["user"] }
	],
	[
		"automation_actions",
		"overview.automation_actions",
		{ source_types: ["automation"] }
	],
	[
		"users",
		"overview.users",
		{ source_types: ["user"] }
	],
	[
		"unconfirmed",
		"overview.unconfirmed",
		{ statuses: ["unconfirmed"] }
	],
	[
		"unknown_origin",
		"overview.unknown",
		{ source_types: ["unknown"] }
	]
], ct = class extends Q {
	static {
		this.properties = {
			...Q.properties,
			range: { state: !0 }
		};
	}
	constructor() {
		super(), this.range = { range: "today" };
	}
	static {
		this.styles = [H, o`
    :host { display: flex; flex-direction: column; gap: 12px; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px; }
    .stat { padding: 12px; text-align: left; cursor: pointer; }
    .stat strong { display: block; font-size: 1.75rem; font-weight: 500; }
    .columns { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr)); gap: 12px; align-items: start; }
    section { padding: 12px; }
    h2 { font-size: 1rem; font-weight: 500; margin: 0 0 8px; }
    ol { list-style: none; margin: 0; padding: 0; }
    ol button { display: flex; gap: 8px; align-items: center; width: 100%; padding: 8px 0; background: none; border: 0; cursor: pointer; text-align: left; }
  `];
	}
	triggers() {
		return ["version", "range"];
	}
	fetch() {
		return this.api.overview(this.range);
	}
	set_(e) {
		this.range = {
			...this.range,
			...e
		};
	}
	open(e) {
		this.emit("show-activity", {
			...this.range,
			...e
		});
	}
	render() {
		let e = this.t, t = this.data;
		return k`
      <div class="row">
        <select class="field range" aria-label=${e("filter.range")}
          @change=${(e) => this.set_({ range: e.target.value })}>
          ${Xe.map((t) => k`<option value=${t} .selected=${this.range.range === t}>${e(`range.${t}`)}</option>`)}
        </select>
        ${this.range.range === "custom" ? ["start_local", "end_local"].map((t) => k`
          <input class="field" type="date" aria-label=${e(t === "start_local" ? "filter.from" : "filter.to")}
            .value=${this.range[t] ?? ""} @change=${(e) => this.set_({ [t]: e.target.value })} />`) : ""}
      </div>
      ${this.state() ?? (t ? k`
        <div class="stats">${st.map(([n, r, i]) => k`
          <button class="card stat" data-stat=${n} @click=${() => this.open(i)}>
            <strong>${t.totals[n] ?? 0}</strong><span class="muted">${e(r)}</span></button>`)}</div>
        <section class="card"><h2>${e("overview.activity_over_time")}</h2>
          <eal-bar-chart .hass=${this.hass} .data=${t.timeline}></eal-bar-chart></section>
        <div class="columns">
          <section class="card"><h2>${e("overview.top_entities")}</h2>
            ${t.top_entities.length ? k`<ol>${t.top_entities.map((t) => k`<li>
              <button @click=${() => this.open({ entity_ids: [t.entity_id] })}>
                ${this.entityIcon(t.entity_id, t.domain)}<span>${t.entity_name ?? t.entity_id}</span>
                <span class="spacer"></span><span class="muted">${G(this.hass, e, t.last, "time")}</span><strong>${t.count}</strong>
              </button></li>`)}</ol>` : k`<div class="notice">${e("empty.records")}</div>`}
          </section>
          <div><h2>${e("overview.recent")}</h2>
            ${t.recent.length ? k`<eal-record-list .hass=${this.hass} .records=${t.recent}></eal-record-list>` : k`<div class="card notice empty">${e("empty.records")}</div>`}
          </div>
        </div>` : "")}
    `;
	}
};
customElements.define("eal-overview-view", ct);
// src/components/confirm-dialog.ts
var lt = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			heading: {},
			message: {},
			phrase: {},
			typed: { state: !0 }
		};
	}
	constructor() {
		super(), this.phrase = "", this.typed = "";
	}
	static {
		this.styles = [H, o`
    .scrim { position: fixed; inset: 0; z-index: 200; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(0, 0, 0, 0.5); }
    .card { padding: 20px; max-width: 440px; width: 100%; }
    h2 { margin: 0 0 8px; font-size: 1.125rem; font-weight: 500; }
    input { width: 100%; margin-top: 4px; }
    .row { justify-content: flex-end; margin-top: 16px; }
  `];
	}
	render() {
		return k`<div class="scrim" @keydown=${(e) => e.key === "Escape" && this.emit("cancelled")}>
      <div class="card" role="alertdialog" aria-modal="true" aria-label=${this.heading}>
        <h2>${this.heading}</h2><p>${this.message}</p>
        ${this.phrase ? k`<label>${this.t("common.type_to_confirm", { phrase: this.phrase })}
          <input class="field" autocomplete="off" .value=${this.typed}
            @input=${(e) => this.typed = e.target.value} /></label>` : j}
        <div class="row">
          <button class="btn cancel" @click=${() => this.emit("cancelled")}>${this.t("common.cancel")}</button>
          <button class="btn danger confirm" ?disabled=${!!this.phrase && this.typed !== this.phrase}
            @click=${() => this.emit("confirmed")}>${this.t("common.confirm")}</button>
        </div>
      </div></div>`;
	}
};
customElements.define("eal-confirm-dialog", lt);
// src/components/tag-input.ts
var ut = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			label: {},
			value: { attribute: !1 },
			suggestions: { attribute: !1 }
		};
	}
	constructor() {
		super(), this.value = [], this.suggestions = [];
	}
	static {
		this.styles = [H, o`
    :host { display: block; }
    .row { margin-top: 4px; }
    input { flex: 1; min-width: 0; }
    .chip { min-height: 30px; padding: 2px 10px; border-radius: 16px; overflow-wrap: anywhere; }
  `];
	}
	add() {
		let e = this.renderRoot.querySelector("input"), t = e.value.split(",").map((e) => e.trim()).filter((e) => e && !this.value.includes(e));
		e.value = "", t.length && this.dispatchEvent(new CustomEvent("value-changed", { detail: [...this.value, ...t] }));
	}
	render() {
		return k`<label>${this.label}</label>
      <div class="row">${this.value.map((e) => k`<button class="btn chip" aria-label=${this.t("filter.remove", { name: e })}
        @click=${() => this.dispatchEvent(new CustomEvent("value-changed", { detail: this.value.filter((t) => t !== e) }))}>
        ${e}<ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>`)}</div>
      <div class="row">
        <input class="field" list="suggestions" aria-label=${this.label}
          @change=${this.add} @keydown=${(e) => e.key === "Enter" && this.add()} />
        <button class="btn" @click=${this.add}>${this.t("common.add")}</button>
      </div>
      <datalist id="suggestions">${this.suggestions.slice(0, 1e3).map((e) => k`<option value=${e.id}>${e.name}</option>`)}</datalist>`;
	}
};
customElements.define("eal-tag-input", ut);
// src/views/settings-view.ts
var dt = [
	["general", [
		["enabled", "bool"],
		["live_updates", "bool"],
		["default_view", "view"],
		["default_range", "range"]
	]],
	["sources", [
		"audit_user",
		"audit_automation",
		"audit_script",
		"audit_api",
		"audit_device",
		"audit_unknown",
		"audit_system",
		"classify_device_changes"
	].map((e) => [e, "bool"])],
	["filtering", [
		["noise_filtering", "bool"],
		["record_read_only_calls", "bool"],
		["restrict_to_included", "bool"],
		["included_domains", "domains"],
		["excluded_domains", "domains"],
		["included_entities", "entities"],
		["excluded_entities", "entities"],
		["included_attributes", "attributes"],
		["excluded_attributes", "attributes"],
		["record_text_values", "bool"]
	]],
	["storage", [[
		"retention_days",
		"number",
		1,
		3650
	], [
		"max_db_size_mb",
		"number",
		10,
		10240
	]]],
	["advanced", [
		[
			"correlation_window",
			"number",
			5,
			600
		],
		["heuristic_correlation", "bool"],
		[
			"queue_limit",
			"number",
			100,
			1e5
		],
		[
			"rate_limit_per_minute",
			"number",
			5,
			1e4
		],
		[
			"duplicate_window",
			"number",
			0,
			60
		],
		[
			"max_payload_bytes",
			"number",
			512,
			65536
		],
		["debug_logging", "bool"]
	]]
], ft = class extends Q {
	static {
		this.properties = {
			...Q.properties,
			changes: { state: !0 },
			message: { state: !0 },
			busy: { state: !0 },
			confirming: { state: !0 }
		};
	}
	constructor() {
		super(), this.changes = {}, this.message = "", this.busy = !1, this.confirming = !1;
	}
	static {
		this.styles = [H, o`
    :host { display: flex; flex-direction: column; gap: 12px; max-width: 860px; width: 100%; margin: 0 auto; }
    section { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
    h2 { margin: 0; font-size: 1.0625rem; font-weight: 500; }
    .setting { display: flex; gap: 12px; align-items: center; justify-content: space-between; min-height: 36px; }
    .setting input[type="number"] { width: 120px; }
    input[type="checkbox"] { width: 20px; height: 20px; accent-color: var(--primary-color); }
    dl { display: grid; grid-template-columns: minmax(130px, 45%) 1fr; gap: 4px 12px; margin: 0; }
    dt { color: var(--secondary-text-color); } dd { margin: 0; overflow-wrap: anywhere; }
    .save { position: sticky; bottom: 0; padding: 10px; }
  `];
	}
	async fetch() {
		let [e, t] = await Promise.all([this.api.config(), this.api.storage()]);
		return {
			...e,
			storage: t
		};
	}
	change(e, t) {
		this.changes = {
			...this.changes,
			[e]: t
		}, this.message = "";
	}
	async run(e) {
		this.busy = !0;
		try {
			this.message = await e(), await this.load(!0);
		} catch (e) {
			this.message = `${this.t("common.error")}: ${e?.message ?? e}`;
		}
		this.busy = !1;
	}
	save() {
		this.run(async () => {
			let e = await this.api.updateConfig(this.changes);
			return this.changes = {}, this.emit("settings-saved", e.settings), this.t("settings.saved");
		});
	}
	suggestions(e) {
		let t = Object.values(this.hass?.states ?? {});
		if (e === "entities") return t.map((e) => ({
			id: e.entity_id,
			name: String(e.attributes.friendly_name ?? e.entity_id)
		}));
		let n = e === "domains" ? t.map((e) => e.entity_id.split(".")[0]) : t.flatMap((e) => Object.keys(e.attributes));
		return [...new Set(n)].sort().map((e) => ({
			id: e,
			name: e
		}));
	}
	control(e, t, n, r) {
		let i = this.t, a = e in this.changes ? this.changes[e] : this.data.settings[e], o = i(`settings.field.${e}`);
		if (t === "domains" || t === "entities" || t === "attributes") return k`<eal-tag-input data-key=${e} .hass=${this.hass} .label=${o} .value=${a}
        .suggestions=${this.suggestions(t)} @value-changed=${(t) => this.change(e, t.detail)}></eal-tag-input>`;
		let s;
		return s = t === "bool" ? k`<input type="checkbox" data-key=${e} .checked=${a}
        @change=${(t) => this.change(e, t.target.checked)} />` : t === "number" ? k`<input class="field" type="number" data-key=${e} min=${n} max=${r} .value=${String(a)}
        @change=${(t) => this.change(e, Number(t.target.value))} />` : k`<select class="field" data-key=${e} @change=${(t) => this.change(e, t.target.value)}>
        ${(t === "view" ? ["table", "timeline"] : [
			"today",
			"yesterday",
			"7d",
			"30d",
			"all"
		]).map((e) => k`<option value=${e} .selected=${e === a}>${i(t === "view" ? `activity.${e}` : `range.${e}`)}</option>`)}</select>`, k`<label class="setting"><span>${o}</span>${s}</label>`;
	}
	storage(e) {
		let t = this.t, n = (e) => G(this.hass, t, e);
		return k`<dl>${[
			["size", We(e.size_bytes)],
			["records", e.records],
			["oldest", n(e.oldest)],
			["latest", n(e.latest)],
			["last_cleanup", e.last_cleanup ? `${n(e.last_cleanup.at)} (${e.last_cleanup.deleted})` : "—"],
			["size_cleanup", e.last_size_cleanup ? `${n(e.last_size_cleanup.at)} (${e.last_size_cleanup.deleted})` : "—"],
			["health", e.health.healthy ? t("storage.healthy") : `${t("storage.unhealthy")} ${e.health.last_error ?? ""}`],
			["integrity", e.last_integrity ? `${n(e.last_integrity.at)}: ${e.last_integrity.result}` : "—"],
			["queue", `${e.health.queue_size} / ${e.health.queue_limit}`],
			["dropped", e.health.dropped_total],
			["rate_limited", e.counters.rate_limited],
			["duplicates", e.counters.duplicates_suppressed],
			["errors", e.counters.errors],
			["pending", e.pending],
			["schema", e.schema_version]
		].map(([e, n]) => k`<dt>${t(`storage.${e}`)}</dt><dd data-storage=${e}>${n}</dd>`)}</dl>`;
	}
	render() {
		let e = this.t, t = this.state();
		if (t) return t;
		if (!this.data) return j;
		let n = Object.keys(this.changes).length > 0;
		return k`
      ${dt.map(([t, n]) => k`<section class="card">
        <h2>${e(`settings.section.${t}`)}</h2>
        ${n.map(([e, t, n, r]) => this.control(e, t, n, r))}
        ${t === "storage" ? this.storage(this.data.storage) : j}
      </section>`)}
      <section class="card">
        <h2>${e("settings.section.maintenance")}</h2>
        <div class="row">
          <button class="btn" @click=${() => V(this.api, "csv", {})}>${e("activity.export_all", { format: "CSV" })}</button>
          <button class="btn" @click=${() => V(this.api, "json", {})}>${e("activity.export_all", { format: "JSON" })}</button>
          <button class="btn cleanup" ?disabled=${this.busy} @click=${() => this.run(async () => {
			let t = await this.api.cleanup();
			return e("settings.cleanup_done", { count: t.expired + t.oversize });
		})}>${e("settings.cleanup")}</button>
          <button class="btn integrity" ?disabled=${this.busy} @click=${() => this.run(async () => e("settings.integrity_done", { result: (await this.api.integrity()).result }))}>${e("settings.integrity")}</button>
          <button class="btn danger clear" ?disabled=${this.busy} @click=${() => this.confirming = !0}>${e("settings.clear")}</button>
        </div>
        <div class="muted">${e("settings.version", { version: this.data.version })}</div>
      </section>
      ${n || this.message ? k`<div class="card row save" role="status">
        <span>${this.message || e("settings.unsaved")}</span><span class="spacer"></span>
        ${n ? k`<button class="btn" @click=${() => this.changes = {}}>${e("common.cancel")}</button>
          <button class="btn primary apply" ?disabled=${this.busy} @click=${this.save}>${e("settings.save")}</button>` : j}
      </div>` : j}
      ${this.confirming ? k`<eal-confirm-dialog .hass=${this.hass} .heading=${e("settings.clear")}
        .message=${e("settings.clear_warning")} phrase="DELETE"
        @cancelled=${() => this.confirming = !1}
        @confirmed=${() => {
			this.confirming = !1, this.run(async () => e("settings.cleared", { count: (await this.api.clear()).deleted }));
		}}></eal-confirm-dialog>` : j}
    `;
	}
};
customElements.define("eal-settings-view", ft);
// src/views/users-view.ts
var pt = class extends Q {
	static {
		this.styles = [H, o`
    :host { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 8px; align-items: start; }
    article { display: flex; flex-direction: column; gap: 8px; padding: 14px; overflow-wrap: anywhere; }
    h2 { margin: 0; font-size: 1.0625rem; font-weight: 500; display: flex; gap: 8px; align-items: center; }
    .notice { grid-column: 1 / -1; }
  `];
	}
	async fetch() {
		return (await this.api.users({})).users;
	}
	render() {
		let e = this.t, t = this.state();
		if (t) return t;
		let n = this.data ?? [];
		return n.length ? k`${n.map((t) => {
			let n = t.username ?? t.user_id, r = {
				range: "all",
				user_ids: [t.user_id]
			};
			return k`<article class="card">
        <h2><ha-icon icon="mdi:account" aria-hidden="true"></ha-icon>${n}</h2>
        <div>${e("users.total", { count: t.count })}</div>
        <div class="muted">${e("users.last")}: ${G(this.hass, e, t.last_ts)}</div>
        <div class="row">${t.top_entities.map((e) => k`<button class="btn"
          @click=${() => this.emit("show-activity", {
				...r,
				entity_ids: [e.entity_id]
			})}>
          ${e.entity_name ?? e.entity_id} (${e.count})</button>`)}</div>
        <div><button class="btn primary history" @click=${() => this.emit("show-activity", r)}>${e("users.history")}</button></div>
      </article>`;
		})}` : k`<div class="card notice empty">${e("empty.users")}</div>`;
	}
};
customElements.define("eal-users-view", pt);
// src/components/detail-drawer.ts
var mt = class extends Z {
	constructor(...e) {
		super(...e), this.onKey = (e) => {
			e.key === "Escape" && this.emit("drawer-closed");
		};
	}
	static {
		this.properties = {
			...Z.properties,
			record: { attribute: !1 },
			api: { attribute: !1 },
			related: { state: !0 },
			copied: { state: !0 }
		};
	}
	static {
		this.styles = [H, o`
    .scrim { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.45); z-index: 100; }
    aside {
      position: fixed; z-index: 101; top: 0; right: 0; bottom: 0; width: min(460px, 100vw);
      overflow: auto; padding: 16px 20px 32px;
      padding-top: calc(16px + var(--safe-area-inset-top, 0px));
      padding-bottom: calc(32px + var(--safe-area-inset-bottom, 0px));
      background: var(--card-background-color); color: var(--primary-text-color);
      box-shadow: -4px 0 24px rgba(0, 0, 0, 0.3);
    }
    @media (max-width: 700px) { aside { width: 100vw; } }
    header { display: flex; gap: 8px; align-items: flex-start; }
    h2 { margin: 0; font-size: 1.25rem; font-weight: 500; flex: 1; overflow-wrap: anywhere; }
    h3 { font-size: 0.9375rem; margin: 20px 0 6px; padding-top: 12px; border-top: 1px solid var(--divider-color); }
    .headline { font-size: 1.375rem; margin: 12px 0; overflow-wrap: anywhere; }
    dl { display: grid; grid-template-columns: minmax(110px, 40%) minmax(0, 1fr); gap: 4px 12px; margin: 8px 0; }
    dt { color: var(--secondary-text-color); }
    dd { margin: 0; overflow-wrap: anywhere; }
    pre { margin: 4px 0; padding: 8px; border-radius: 8px; background: var(--secondary-background-color);
      white-space: pre-wrap; overflow-wrap: anywhere; font-size: 0.8125rem; }
    table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    th, td { text-align: left; padding: 4px 6px 4px 0; border-bottom: 1px solid var(--divider-color); overflow-wrap: anywhere; }
    ul { padding-left: 18px; margin: 6px 0; }
    .actions { margin-top: 16px; }
  `];
	}
	connectedCallback() {
		super.connectedCallback(), window.addEventListener("keydown", this.onKey);
	}
	disconnectedCallback() {
		window.removeEventListener("keydown", this.onKey), super.disconnectedCallback();
	}
	willUpdate(e) {
		let t = e.get("record");
		e.has("record") && t?.id !== this.record.id && (this.related = void 0, this.copied = !1);
	}
	firstUpdated() {
		this.renderRoot.querySelector(".close")?.focus();
	}
	technical() {
		return JSON.stringify(this.record, null, 2);
	}
	async copy() {
		let e = this.technical();
		try {
			await navigator.clipboard.writeText(e);
		} catch {
			let t = document.createElement("textarea");
			t.value = e, document.body.appendChild(t), t.select(), document.execCommand("copy"), t.remove();
		}
		this.copied = !0;
	}
	async loadRelated() {
		this.related = (await this.api.related(this.record.id)).records;
	}
	evidence(e) {
		return this.t(`evidence.${e.code}`, e);
	}
	rows(e) {
		return k`<dl>${e.filter(([, e]) => e != null && e !== "").map(([e, t]) => k`<dt>${this.t(e)}</dt><dd>${t}</dd>`)}</dl>`;
	}
	render() {
		let e = this.record, t = this.t, n = K(e), r = q(t, this.hass, e, n), i = (e) => e ? G(this.hass, t, e, "precise") : null, a = e.service_domain ? `${e.service_domain}.${e.service_name}` : null, o = (r) => Le(t, this.hass, n ?? {
			property: "state",
			unit: null
		}, r, e.domain), s = Y(t, e), c = e.metadata?.correlation_methods ?? [];
		return k`
      <div class="scrim" @click=${() => this.emit("drawer-closed")}></div>
      <aside role="dialog" aria-modal="true" aria-label=${s}>
        <header>
          ${this.entityIcon(e.entity_id, e.domain)}<h2>${s}</h2>
          <button class="btn close" aria-label=${t("common.close")} @click=${() => this.emit("drawer-closed")}>
            <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>
        </header>
        <div class="muted">${r.label}</div>
        ${e.kind === "system" ? j : k`<div class="headline">${r.previous} → ${r.next}
          ${r.note === "requested" ? k`<span class="muted">${t("value.requested")}</span>` : j}</div>`}
        ${this.rows([
			["detail.initiated_by", J(t, e)],
			["detail.source", this.sourceBadge(e)],
			["detail.mechanism", e.source_name && e.source_name !== e.actor ? e.source_name : null],
			["detail.requested_at", i(e.request_ts)],
			["detail.confirmed_at", e.status === "confirmed" ? i(e.confirm_ts) : null],
			["detail.time", e.request_ts ? null : i(e.ts)],
			["detail.status", this.statusBadge(e)],
			["detail.attribution", t(`confidence.${e.confidence}`)],
			["detail.area", e.area_name],
			["detail.device", e.device_name],
			["detail.entity_id", e.entity_id],
			["detail.service", a]
		])}
        ${n && n.property !== "execution" ? this.rows([
			["detail.requested_value", n.has_requested ? o(n.requested) : t("value.nothing_requested")],
			["detail.previous_value", o(n.previous)],
			["detail.observed_value", n.has_observed ? o(n.observed) : t("value.not_observed")]
		]) : j}
        ${e.changes.length > 1 ? k`<h3>${t("detail.all_changes")}</h3><table>
          <tr><th>${t("column.property")}</th><th>${t("column.previous")}</th><th>${t("value.requested_title")}</th><th>${t("value.observed_title")}</th></tr>
          ${e.changes.map((n) => {
			let r = q(t, this.hass, e, n);
			return k`<tr><td>${r.label}</td><td>${r.previous}</td><td>${n.has_requested ? r.requested || r.next : "—"}</td>
              <td>${n.has_observed ? r.next : "—"}</td></tr>`;
		})}</table>` : j}

        <h3>${t("detail.evidence")}</h3>
        <p>${t(`confidence_help.${e.confidence}`)}</p>
        ${c.includes("heuristic") ? k`<p class="heuristic">${t("detail.heuristic_explanation")}</p>` : j}
        ${e.status === "unconfirmed" ? k`<p>${t(e.metadata?.no_observable_effect ? "detail.no_effect" : "detail.unconfirmed_explanation")}</p>` : j}
        <ul>${(e.evidence ?? []).map((e) => k`<li>${this.evidence(e)}</li>`)}</ul>

        <div class="row actions">
          ${e.entity_id ? k`
            <button class="btn" @click=${() => this.emit("hass-more-info", { entityId: e.entity_id })}>${t("detail.open_entity")}</button>
            <button class="btn" @click=${() => this.emit("show-activity", {
			range: "all",
			entity_ids: [e.entity_id]
		})}>${t("detail.entity_history")}</button>` : j}
          ${e.user_id || e.actor ? k`<button class="btn" @click=${() => this.emit("show-activity", e.user_id ? {
			range: "all",
			user_ids: [e.user_id]
		} : {
			range: "all",
			actors: [e.actor]
		})}>${t("detail.actor_history")}</button>` : j}
          <button class="btn related" @click=${this.loadRelated}>${t("detail.related")}</button>
        </div>
        ${this.related ? k`<ul>${this.related.length ? this.related.map((e) => k`<li>
          <button class="link" @click=${() => this.emit("record-selected", e)}>
            ${G(this.hass, t, e.ts, "time")} · ${Y(t, e)} · ${q(t, this.hass, e, K(e)).summary}</button>
          </li>`) : k`<li>${t("detail.no_related")}</li>`}</ul>` : j}

        <h3>${t("detail.technical")}</h3>
        ${this.rows([
			["detail.record_id", e.id],
			["detail.context_id", e.context_id],
			["detail.parent_id", e.parent_id],
			["detail.correlation_id", e.correlation_id]
		])}
        ${e.service_data ? k`<div class="muted">${t("detail.service_data")}</div><pre>${JSON.stringify(e.service_data, null, 2)}</pre>` : j}
        <details><summary>${t("detail.raw")}</summary><pre>${this.technical()}</pre></details>
        <div class="row actions"><button class="btn copy" @click=${this.copy}>${t(this.copied ? "detail.copied" : "detail.copy")}</button></div>
      </aside>`;
	}
};
customElements.define("eal-detail-drawer", mt);
// src/components/panel.ts
var ht = [
	"overview",
	"activity",
	"entities",
	"users",
	"settings"
], gt = 870, _t = 800, vt = 3e4, $ = class extends Z {
	static {
		this.properties = {
			...Z.properties,
			narrow: { type: Boolean },
			prefs: { state: !0 },
			filters: { state: !0 },
			options: { state: !0 },
			settings: { state: !0 },
			today: { state: !0 },
			selected: { state: !0 },
			compact: { state: !0 },
			live: { state: !0 },
			version: { state: !0 },
			failure: { state: !0 }
		};
	}
	constructor() {
		super(), this.api = new Te(() => this.hass), this.pending = [], this.started = !1, this.optionsAt = 0, this.prefs = Oe(), this.compact = !1, this.live = !1, this.version = 0, this.failure = "", this.narrow = !1;
	}
	static {
		this.styles = [H, o`
    :host {
      display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden;
      background: var(--primary-background-color); color: var(--primary-text-color);
      font-family: var(--ha-font-family-body, Roboto, "Noto Sans", sans-serif); line-height: 1.4;
    }
    header {
      display: flex; align-items: center; gap: 12px; padding: 8px 16px;
      padding-top: calc(8px + var(--safe-area-inset-top, 0px));
      background: var(--app-header-background-color, var(--primary-color));
      color: var(--app-header-text-color, var(--text-primary-color, #fff));
      border-bottom: var(--app-header-border-bottom, none);
    }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 400; }
    .subtitle { font-size: 0.8125rem; opacity: 0.8; }
    header button { background: none; border: 0; color: inherit; cursor: pointer; min-width: 40px; min-height: 40px; }
    .live { display: flex; align-items: center; gap: 6px; font-size: 0.875rem; white-space: nowrap; }
    .dot { width: 8px; height: 8px; border-radius: 50%; border: 1px solid currentColor; }
    .dot.on { background: currentColor; }
    .scroll { flex: 1; overflow: auto; padding-bottom: var(--safe-area-inset-bottom, 0px); }
    .content { max-width: 1400px; margin: 0 auto; padding: 12px; display: flex; flex-direction: column; gap: 12px; }
    .summary { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); overflow: hidden; }
    .summary div { padding: 8px 12px; text-align: center; }
    .summary div + div { border-left: 1px solid var(--divider-color); }
    .summary strong { display: block; font-size: 1.25rem; font-weight: 500; }
    nav { display: flex; gap: 4px; overflow-x: auto; border-bottom: 1px solid var(--divider-color); }
    nav button {
      background: none; border: 0; border-bottom: 2px solid transparent; padding: 10px 14px; min-height: 44px;
      cursor: pointer; white-space: nowrap;
    }
    nav button[aria-selected="true"] { border-bottom-color: var(--primary-color); color: var(--primary-color); font-weight: 500; }
    @media (max-width: 600px) {
      header { padding-left: 4px; padding-right: 4px; gap: 4px; }
      .subtitle { display: none; }
      .summary div { padding: 6px 2px; }
      .summary .muted { font-size: 0.6875rem; }
      nav button { padding: 10px; }
      .content { padding: 8px; }
    }
  `];
	}
	connectedCallback() {
		super.connectedCallback(), typeof ResizeObserver < "u" && (this.observer = new ResizeObserver(([e]) => {
			e.contentRect.width && (this.compact = e.contentRect.width < gt);
		}), this.observer.observe(this)), this.started && this.connectLive();
	}
	disconnectedCallback() {
		this.observer?.disconnect(), this.unsubscribe?.(), this.unsubscribe = void 0, this.live = !1, window.clearTimeout(this.timer), this.timer = void 0, super.disconnectedCallback();
	}
	updated(e) {
		e.has("hass") && this.hass && !this.started && this.hass.user?.is_admin !== !1 && (this.started = !0, this.start());
	}
	async start() {
		try {
			let { settings: e } = await this.api.config();
			this.settings = e, this.filters ??= { range: e.default_range }, this.failure = "", await Promise.all([this.refreshSummary(), this.connectLive()]);
		} catch (e) {
			this.failure = e?.message ?? String(e), this.filters ??= { range: "today" };
		}
	}
	async refreshSummary() {
		this.today = (await this.api.overview({ range: "today" })).totals, Date.now() - this.optionsAt > vt && (this.optionsAt = Date.now(), this.options = await this.api.filterOptions());
	}
	async connectLive() {
		if (this.unsubscribe) return;
		let e = await this.api.subscribe((e) => this.onLive(e));
		this.isConnected ? (this.unsubscribe = e, this.live = !0) : e();
	}
	onLive(e) {
		this.pending.push(e), this.timer ??= window.setTimeout(() => void this.applyLive(), _t);
	}
	async applyLive() {
		this.timer = void 0;
		let e = this.pending.splice(0), t = e.find((e) => e.event !== "records");
		e.some((e) => e.event === "config") && (this.settings = (await this.api.config()).settings);
		let n = t ?? {
			event: "records",
			ids: [...new Set(e.flatMap((e) => e.ids ?? []))],
			created: e.flatMap((e) => e.created ?? [])
		}, r = this.view();
		this.prefs.tab === "activity" ? await r?.live(n) : this.prefs.tab !== "settings" && await r?.load(!0), await this.refreshSummary();
	}
	view() {
		return this.renderRoot.querySelector(".view");
	}
	get scroller() {
		return this.renderRoot.querySelector(".scroll");
	}
	setPrefs(e) {
		this.prefs = {
			...this.prefs,
			...e
		}, ke(this.prefs);
	}
	showActivity(e) {
		this.selected = void 0, this.filters = e, this.setPrefs({ tab: "activity" }), this.scroller?.scrollTo?.({ top: 0 });
	}
	menu() {
		return customElements.get("ha-menu-button") ? k`<ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button>` : this.narrow ? k`<button aria-label=${this.t("common.menu")}
      @click=${() => this.emit("hass-toggle-menu")}><ha-icon icon="mdi:menu"></ha-icon></button>` : j;
	}
	content() {
		let e = {
			hass: this.hass,
			api: this.api,
			version: this.version
		};
		switch (this.prefs.tab) {
			case "activity": return k`<eal-activity-view class="view" .hass=${e.hass} .api=${e.api} .version=${e.version}
          .filters=${this.filters} .prefs=${this.prefs} .options=${this.options} ?compact=${this.compact}
          .defaultView=${this.settings?.default_view ?? "table"}
          .atTop=${() => (this.scroller?.scrollTop ?? 0) < 200 && !this.selected}></eal-activity-view>`;
			case "entities": return k`<eal-entities-view class="view" .hass=${e.hass} .api=${e.api} .version=${e.version}></eal-entities-view>`;
			case "users": return k`<eal-users-view class="view" .hass=${e.hass} .api=${e.api} .version=${e.version}></eal-users-view>`;
			case "settings": return k`<eal-settings-view class="view" .hass=${e.hass} .api=${e.api} .version=${e.version}></eal-settings-view>`;
			default: return k`<eal-overview-view class="view" .hass=${e.hass} .api=${e.api} .version=${e.version}></eal-overview-view>`;
		}
	}
	render() {
		if (!this.hass) return j;
		let e = this.t;
		return this.hass.user && !this.hass.user.is_admin ? k`<div class="notice error" role="alert">${e("common.admin_only")}</div>` : k`
      <header>
        ${this.menu()}
        <div><h1>${e("title")}</h1><div class="subtitle">${e("subtitle")}</div></div>
        <span class="spacer"></span>
        <span class="live" role="status"><span class="dot ${this.live && this.settings?.live_updates ? "on" : ""}"></span>
          ${e(this.live && this.settings?.live_updates ? "live.on" : "live.off")}</span>
        <button class="settings" aria-label=${e("tab.settings")} @click=${() => this.setPrefs({ tab: "settings" })}>
          <ha-icon icon="mdi:cog" aria-hidden="true"></ha-icon></button>
      </header>
      <div class="scroll"
        @show-activity=${(e) => this.showActivity(e.detail)}
        @filters-changed=${(e) => this.filters = e.detail}
        @record-selected=${(e) => this.selected = e.detail}
        @prefs-changed=${(e) => this.setPrefs(e.detail)}
        @scroll-top=${() => this.scroller?.scrollTo?.({ top: 0 })}
        @settings-saved=${(e) => this.settings = e.detail}>
        <div class="content">
          <div class="card summary">${[
			["total", "summary.actions"],
			["users", "summary.users"],
			["automation_actions", "summary.automations"],
			["unconfirmed", "summary.unconfirmed"]
		].map(([t, n]) => k`<div data-summary=${t}>
            <strong>${this.today?.[t] ?? "–"}</strong><span class="muted">${e(n)}</span></div>`)}</div>
          <nav role="tablist">${ht.map((t) => k`<button role="tab" data-tab=${t}
            aria-selected=${this.prefs.tab === t} @click=${() => this.setPrefs({ tab: t })}>${e(`tab.${t}`)}</button>`)}</nav>
          ${this.failure ? k`<div class="card notice error" role="alert">${e("common.error")}: ${this.failure}
            <div><button class="btn" @click=${() => this.start()}>${e("common.retry")}</button></div></div>` : j}
          ${this.filters ? this.content() : k`<div class="notice" role="status">${e("common.loading")}</div>`}
        </div>
      </div>
      ${this.selected ? k`<eal-detail-drawer .hass=${this.hass} .api=${this.api} .record=${this.selected}
        @drawer-closed=${() => this.selected = void 0}
        @record-selected=${(e) => this.selected = e.detail}
        @show-activity=${(e) => this.showActivity(e.detail)}
        @hass-more-info=${() => this.selected = void 0}></eal-detail-drawer>` : j}
    `;
	}
};
customElements.define("entity-audit-log-panel", $);
export { $ as AuditLogPanel };

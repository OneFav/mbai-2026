// Shared by the card preview and the offline letter. Run sync_letter.py after edits.
const MBAI_METRICS = [
  ['moon', '躺平度', 'scaling'],
  ['chip', '显存健康', 'memory'],
  ['alien', '抽象指数', 'abstract'],
  ['heart', '存活概率', 'survival'],
  ['bolt', '独立水平', 'independence']
];

function requireMBAIStats(payload) {
  const stats = payload?.stats;
  if (!stats || typeof stats !== 'object' || Array.isArray(stats)) {
    throw Error('缺少 stats，请让 Agent 按人格问卷逐项评分。');
  }
  const scores = {};
  if ('intimacy' in stats && !('independence' in stats)) {
    throw Error('这是旧版评分。请让 Agent 按新版问卷重新评估存活概率与独立水平。');
  }
  for (const [,,key] of MBAI_METRICS) {
    const value = stats[key];
    if (!Object.hasOwn(stats, key) || !Number.isInteger(value) || value < 0 || value > 100) {
      throw Error('stats.' + key + ' 必须是 0～100 的整数，请让 Agent 按人格问卷补全。');
    }
    scores[key] = value;
  }
  return scores;
}

// The questionnaire uses the raw band for its text, health for the owl and colour.
// Keep the score itself unchanged, including on inverse scales.
function mbaiEnergy(rules, key, value) {
  const band = Math.round(value / 25);
  const health = rules.reverse.includes(key) ? 4 - band : band;
  return {band, health, color:rules.palette[health]};
}

// Same 25 cells as the questionnaire. A partial cell and marker show single points.
// Mirror the pixel coordinates in render_card.py for the standalone PNG export.
function drawMBAIEnergy(ctx, y, value, color) {
  function rect(x, top, w, h, fill) {
    ctx.fillStyle = fill;
    ctx.fillRect(x, top, w, h);
  }
  const start = 290, width = 447;
  const filled = color ? Math.round(width * value / 100) : 0;
  rect(start-5, y-20, width+10, 40, '#455587');
  rect(start-3, y-18, width+6, 36, '#060b21');
  for (let i=0; i<25; i++) {
    const x = start + i*18;
    const w = Math.min(15, filled - i*18);
    rect(x, y-15, 15, 30, '#242d50');
    rect(x, y-15, 15, 4, '#384365');
    if (w<=0) continue;
    rect(x, y-15, w, 30, color);
    rect(x, y-15, w, 3, '#ffffff99');
    rect(x, y-1, w, 12, '#120b2c1c');
    rect(x, y+11, w, 4, '#05052142');
  }
  if (!color) return;
  const tip = start + filled;
  rect(tip-8, y-24, 16, 48, '#09112b');
  rect(tip-6, y-22, 12, 44, color);
  rect(tip-4, y-20, 8, 37, '#ffffff');
  rect(tip-1, y-8, 2, 16, '#182246');
}

function mbaiStamps(data, ids) {
  if (!Array.isArray(ids)) return [];
  const selected = ids.map(id => data.stamps.find(stamp =>
    stamp.id === id || stamp.label.toLowerCase() === String(id).toLowerCase()));
  return [...new Set(selected.filter(Boolean))].slice(0, 2);
}

async function createMBAICardRenderer(DATA) {
  // Decode once before either canvas is painted, including the first PNG export.
  const mark = DATA.layout.zbar;
  const logo = new Image();
  logo.src = 'data:image/png;base64,' + mark.png;
  await logo.decode();

  const CJK_FONT = '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif';
  const MONO_FONT = '"SF Mono", "JetBrains Mono", Menlo, Consolas, "Courier New", monospace';

  function findSpecies(id) {
    if (!DATA || !DATA.species) return null;
    if (!id) return DATA.species[0];
    const norm = String(id).trim().toLowerCase();
    return (
      DATA.species.find(s => s.id.toLowerCase() === norm) ||
      DATA.species.find(s => s.name === id) ||
      DATA.species.find(s => s.id.toLowerCase().includes(norm)) ||
      DATA.species[0]
    );
  }

  // Draw crisp stepped 8-bit pixel rectangle (notched corners)
  function drawPixelBox(ctx, x, y, w, h, fill, border, innerHighlight, notch = 6, bw = 4) {
    ctx.fillStyle = fill;
    ctx.fillRect(x + notch, y, w - notch * 2, h);
    ctx.fillRect(x, y + notch, w, h - notch * 2);

    if (border) {
      ctx.fillStyle = border;
      // Top & bottom
      ctx.fillRect(x + notch, y, w - notch * 2, bw);
      ctx.fillRect(x + notch, y + h - bw, w - notch * 2, bw);
      // Left & right
      ctx.fillRect(x, y + notch, bw, h - notch * 2);
      ctx.fillRect(x + w - bw, y + notch, bw, h - notch * 2);
      // Corner notch connectors
      if (notch > 0) {
        ctx.fillRect(x + bw, y + bw, notch - bw + 2, bw);
        ctx.fillRect(x + w - notch - 2, y + bw, notch - bw + 2, bw);
        ctx.fillRect(x + bw, y + h - bw * 2, notch - bw + 2, bw);
        ctx.fillRect(x + w - notch - 2, y + h - bw * 2, notch - bw + 2, bw);
      }
    }

    if (innerHighlight) {
      ctx.fillStyle = innerHighlight;
      ctx.fillRect(x + notch + bw, y + bw, w - (notch + bw) * 2, 3);
    }
  }

  function drawRainbowBorder(ctx, x, y, w, h, bw = 8) {
    const colors = ['#38BDF8', '#A855F7', '#F472B6', '#FACC15', '#34D399'];
    const seg = 36;
    let idx = 0;
    for (let px = x + 12; px < x + w - 12; px += seg) {
      ctx.fillStyle = colors[idx++ % colors.length];
      ctx.fillRect(px, y, Math.min(seg, x + w - 12 - px), bw);
      ctx.fillRect(px, y + h - bw, Math.min(seg, x + w - 12 - px), bw);
    }
    for (let py = y + 12; py < y + h - 12; py += seg) {
      ctx.fillStyle = colors[idx++ % colors.length];
      ctx.fillRect(x, py, bw, Math.min(seg, y + h - 12 - py));
      ctx.fillRect(x + w - bw, py, bw, Math.min(seg, y + h - 12 - py));
    }
    // Corner gold pixels
    ctx.fillStyle = '#FEF08A';
    ctx.fillRect(x + 6, y + 6, 10, 10);
    ctx.fillRect(x + w - 16, y + 6, 10, 10);
    ctx.fillRect(x + 6, y + h - 16, 10, 10);
    ctx.fillRect(x + w - 16, y + h - 16, 10, 10);
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    const chars = Array.from(String(text || ''));
    const lines = [];
    let cur = '';
    for (const ch of chars) {
      if (ch === '\n') {
        lines.push(cur);
        cur = '';
        continue;
      }
      const test = cur + ch;
      if (ctx.measureText(test).width > maxWidth && cur.length > 0) {
        const prev = Array.from(cur);
        if ('。，、？！：；…》）”’」】'.includes(ch) && prev.length > 1) {
          cur = prev.pop() + ch;
          lines.push(prev.join(''));
        } else {
          lines.push(cur);
          cur = ch;
        }
        if (maxLines && lines.length >= maxLines) break;
      } else {
        cur = test;
      }
    }
    if (cur && (!maxLines || lines.length < maxLines)) {
      lines.push(cur);
    }
    if (maxLines && lines.length === maxLines) {
      const joined = lines.join('');
      if (joined.length < chars.join('').length) {
        let last = lines[maxLines - 1];
        while (last.length > 1 && ctx.measureText(last + '…').width > maxWidth) {
          last = last.slice(0, -1);
        }
        lines[maxLines - 1] = last + '…';
      }
    }
    return lines;
  }

  function drawSingleLineEllipsis(ctx, text, x, y, maxWidth) {
    let s = String(text || '');
    if (ctx.measureText(s).width <= maxWidth) {
      ctx.fillText(s, x, y);
      return;
    }
    while (s.length > 1 && ctx.measureText(s + '…').width > maxWidth) {
      s = s.slice(0, -1);
    }
    ctx.fillText(s + '…', x, y);
  }

  function drawBackgroundBase(ctx, W, H, theme, isSSR, isUR) {
    ctx.fillStyle = theme.bg;
    ctx.fillRect(0, 0, W, H);
    // Outer stepped 8-bit frame
    ctx.fillStyle = '#03050c';
    ctx.fillRect(10, 10, W - 20, H - 20);
    ctx.fillStyle = theme.bg;
    ctx.fillRect(22, 22, W - 44, H - 44);
    if (isUR) {
      drawRainbowBorder(ctx, 18, 18, W - 36, H - 36, 8);
      drawPixelBox(ctx, 30, 30, W - 60, H - 60, 'transparent', '#FEF08A', null, 6, 3);
    } else {
      drawPixelBox(ctx, 18, 18, W - 36, H - 36, 'transparent', theme.border, theme.borderLight, 10, 8);
      drawPixelBox(ctx, 30, 30, W - 60, H - 60, 'transparent', isSSR ? '#FEF08A' : theme.border, null, 6, 3);
    }

    // 4 pixel corner rivets
    const rivetColor = isSSR || isUR ? '#FEF08A' : theme.accent;
    ctx.fillStyle = rivetColor;
    [[36, 36], [W - 46, 36], [36, H - 46], [W - 46, H - 46]].forEach(([rx, ry]) => {
      ctx.fillRect(rx, ry, 10, 10);
      ctx.fillStyle = '#000';
      ctx.fillRect(rx + 3, ry + 3, 4, 4);
      ctx.fillStyle = rivetColor;
    });
  }

  function drawRubberStamp(ctx, stampObj, cx, cy, angleDeg, isGolden) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate((angleDeg * Math.PI) / 180);
    ctx.scale(1.15,1.15);

    const sw = 212;
    const sh = 74;
    const ink = isGolden ? '#FDE047' : '#FF3B5C';
    const bg = isGolden ? 'rgba(20, 14, 4, 0.86)' : 'rgba(28, 6, 14, 0.86)';

    ctx.fillStyle = bg;
    ctx.fillRect(-sw / 2, -sh / 2, sw, sh);

    // Outer & inner stepped stamp borders
    ctx.strokeStyle = ink;
    ctx.lineWidth = 5;
    ctx.strokeRect(-sw / 2, -sh / 2, sw, sh);
    ctx.lineWidth = 2;
    ctx.strokeRect(-sw / 2 + 7, -sh / 2 + 7, sw - 14, sh - 14);

    // Text
    ctx.fillStyle = ink;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = `900 22px ${MONO_FONT}`;
    ctx.fillText(`★ ${stampObj.label} ★`, 0, -10, sw - 30);
    ctx.font = `700 15px ${CJK_FONT}`;
    ctx.fillText(stampObj.sub, 0, 16);

    ctx.restore();
  }

  // Integer pixel grids are shared with the standalone renderer.
  function grid(ctx, rows, palette, x, y, scale) {
    rows.forEach((row, j) => {
      for (let i = 0; i < row.length;) {
        let end = i + 1;
        while (row[end] === row[i]) end++;
        const color = palette[row[i]];
        if (color) {
          ctx.fillStyle = color;
          ctx.fillRect(x + i * scale, y + j * scale, (end - i) * scale, scale);
        }
        i = end;
      }
    });
  }

  function icon(ctx, key, x, y, scale, color) {
    grid(ctx, DATA.layout.icons[key], {'#':color, w:'#fffde8', k:'#100c1b', o:'#ff9261', a:color, c:'#ffdb80'}, x, y, scale);
  }

  function word(ctx, text, x, y, scale, color, bold = 0) {
    ctx.fillStyle = color;
    for (const letter of text.toUpperCase()) {
      DATA.layout.type[letter].forEach((bits, row) => {
        for (let i = 0; i < 5; i++) {
          if (bits & (16 >> i)) ctx.fillRect(x + i * scale, y + row * scale, scale + bold, scale);
        }
      });
      x += 6 * scale + bold;
    }
  }

  function text(ctx, value, x, y, width, size, color, align='left', weight=700) {
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.fillStyle = color;
    do { ctx.font = `${weight} ${size--}px ${CJK_FONT}`; }
    while (size >= 19 && ctx.measureText(value).width > width);
    drawSingleLineEllipsis(ctx, value, x, y, width);
  }

  function rule(ctx, y, theme) {
    ctx.fillStyle = theme.border;
    ctx.globalAlpha = 0.48;
    ctx.fillRect(49, y, 802, 2);
    ctx.globalAlpha = 1;
  }

  function header(ctx, sp, theme) {
    const num = String(DATA.species.indexOf(sp) + 1).padStart(3,'0');
    icon(ctx,'alien',50,49,4,theme.border);
    word(ctx,'MBAI',114,51,5,theme.text,1);
    word(ctx,'·2026',237,51,5,theme.border,1);
    text(ctx,`#${num} / 020`,420,69,195,29,theme.text);
    drawPixelBox(ctx,646,44,206,48,theme.border,null,null,6);
    const label = sp.rarity;
    const step = label.length > 3 ? 4 : 5;
    const x = 749 - Math.floor(((label.length * 6 - 1) * step + (label==='COMMON'?38:0))/2);
    if (label==='COMMON') icon(ctx,'medal',x,54,4,theme.panel);
    word(ctx,label,x+(label==='COMMON'?38:0),68-Math.floor(step*3.5),step,theme.panel);
  }

  function landscape(ctx, theme, y) {
    grid(ctx, DATA.layout.sky, theme.sky, 45, y, 5);
  }

  function portrait(ctx, sp, cx, y, size) {
    const scale = Math.floor(size/sp.sprite.grid.length);
    const extent = scale * sp.sprite.grid.length;
    ctx.fillStyle = '#10091c99';
    ctx.fillRect(cx - Math.floor(extent * .38), y + extent - 23, Math.floor(extent * .76), 14);
    grid(ctx, sp.sprite.grid, sp.sprite.palette, cx - extent/2, y, scale);
  }

  function cover(ctx, sp, theme, art) {
    const top = 105;
    landscape(ctx, theme, top);
    if (art) {
      const wide = art.width / art.height >= 1.9;
      const maxW = wide ? 810 : 395;
      const factor = Math.min(maxW/art.width,315/art.height);
      const w = Math.round(art.width*factor), h = Math.round(art.height*factor);
      ctx.save();
      ctx.imageSmoothingEnabled = art.width > w;
      ctx.drawImage(art, (wide?450:646)-Math.floor(w/2), top+Math.floor((315-h)/2), w, h);
      if (wide) {
        const shade = ctx.createLinearGradient(45,0,490,0);
        shade.addColorStop(0,'#100d23c9'); shade.addColorStop(1,'#100d2300');
        ctx.fillStyle = shade;
        ctx.fillRect(45,top,445,315);
      }
      ctx.restore();
    } else {
      portrait(ctx, sp, 650, top+8, 288);
    }

    const count = sp.id.length, step = Math.min(17,Math.floor(365/(count*6-1)));
    const weight = step >= 11 ? 3 : 1;
    const w = (6*count-1)*step + count*weight;
    const x = 252 - Math.floor(w/2), y = top+110-Math.floor(3.5*step);
    word(ctx,sp.id,x+5,y+9,step,'#130d1b',weight);
    word(ctx,sp.id,x,y+4,step,theme.border,weight);
    word(ctx,sp.id,x,y,step,'#fff1c4',weight);
    drawPixelBox(ctx,75,top+189,354,61,'#150f21eb',null,null,6);
    icon(ctx,'star',92,top+212,3,theme.border);
    icon(ctx,'star',396,top+212,3,theme.border);
    text(ctx,sp.name,252,top+220,272,45,theme.accent,'center',900);
    ctx.strokeStyle=theme.border;
    ctx.lineWidth=3;
    ctx.strokeRect(45,top,810,315);
  }

  function drawZbar(ctx) {
    ctx.drawImage(logo, mark.x, mark.y);
  }

  function renderFront(ctx, sp, payload, art, frame) {
    drawFront(ctx, sp, payload, art, frame, requireMBAIStats(payload));
  }

  // Only the public preview calls this. A JSON flag cannot bypass scoring.
  function renderSampleFront(ctx, sp, payload, art, frame) {
    drawFront(ctx, sp, payload, art, frame, null);
  }

  function drawFront(ctx, sp, payload, art, frame, stats) {
    const t = DATA.themes[sp.theme];
    drawBackgroundBase(ctx,900,1200,t,sp.theme==='ssr',sp.theme==='ur');
    if (frame) ctx.drawImage(frame,0,0,900,1200);
    header(ctx,sp,t);
    cover(ctx,sp,t,art);
    MBAI_METRICS.forEach(([key,label,id],i)=>{
      const y = 476+i*64;
      const val = stats?.[id];
      const color = stats && mbaiEnergy(DATA.layout.energy, id, val).color;
      icon(ctx,key,55,y-22,4,color || t.border);
      text(ctx,label,118,y,154,37,t.text);
      drawMBAIEnergy(ctx,y,val,color);
      text(ctx,stats ? val+'%' : '待评分',848,y,96,stats ? 36 : 29,color || t.borderLight,'right',900);
    });

    icon(ctx,'skull',55,794,4,t.border);
    text(ctx,'硅基判词',118,816,210,43,t.border,'left',900);
    for (let x=314; x<846; x+=18) ctx.fillRect(x,814,9,5);
    const verdict=String(payload.verdict || sp.verdict).trim().replace(/\s*\n\s*/g,'');
    let lines, size;
    for (size=45;size>=25;size--) {
      ctx.font=`650 ${size}px ${CJK_FONT}`;
      lines=wrapLines(ctx,verdict,786,4);
      if (lines.join('')===verdict) break;
    }
    const pitch=Math.min(65,Math.round(size*1.46));
    ctx.fillStyle=t.text;
    lines.forEach((line,i)=>ctx.fillText(line,56,971+(i-(lines.length-1)/2)*pitch));
    ctx.fillStyle=t.border;
    for(let x=55;x<117;x+=17) ctx.fillRect(x,1129,10,16);
    ctx.globalAlpha=.5;
    ctx.fillRect(131,1135,561,3);
    ctx.globalAlpha=1;
    drawZbar(ctx);
  }

  function renderBack(ctx,sp,payload,frame) {
    const t=DATA.themes[sp.theme], partner=findSpecies(sp.pair.targetId);
    drawBackgroundBase(ctx,900,1200,t,sp.theme==='ssr',sp.theme==='ur');
    if(frame)ctx.drawImage(frame,0,0,900,1200);
    header(ctx,sp,t);
    text(ctx,'相爱相杀认亲指南',450,166,790,46,t.accent,'center',900);
    icon(ctx,'bolt',167,141,4,t.border);
    icon(ctx,'bolt',685,141,4,t.border);
    landscape(ctx,t,225);
    portrait(ctx,sp,247,235,288);
    portrait(ctx,partner,653,235,288);
    icon(ctx,sp.pair.type==='反义'||sp.pair.type==='宿敌'?'bolt':'heart',402,318,8,t.accent);
    text(ctx,sp.id+' · '+sp.name,247,583,375,30,t.text,'center');
    text(ctx,partner.id+' · '+partner.name,653,583,375,30,t.text,'center');
    const stamps = mbaiStamps(DATA, payload.stamps);
    const note = String(payload.inscription || '').trim().replace(/\s+/g,' ');
    const stamped = stamps.length > 0;
    text(ctx,'命定'+sp.pair.type,450,note ? 662 : 683,675,42,t.accent,'center',900);

    if (note) {
      text(ctx,sp.pair.desc,450,717,775,29,t.text,'center');
      rule(ctx,763,t);
      text(ctx,'给 '+(payload.nickname||'你')+' 的卡背题字',450,stamped ? 806 : 833,760,31,t.borderLight,'center');
      let lines;
      for (let size=stamped?36:42;size>=22;size--) {
        ctx.font='700 '+size+'px '+CJK_FONT;
        lines=wrapLines(ctx,note,768,3);
        if (lines.join('')===note) break;
      }
      ctx.fillStyle=t.text;
      const cy=stamped ? 899 : 957;
      lines.forEach((line,i)=>ctx.fillText(line,450,cy+(i-(lines.length-1)/2)*(stamped ? 44 : 56)));
    } else {
      ctx.font='700 35px '+CJK_FONT;
      ctx.fillStyle=t.text;
      const lines=wrapLines(ctx,sp.pair.desc,768,3);
      const cy=stamped ? 775 : 832;
      lines.forEach((line,i)=>ctx.fillText(line,450,cy+(i-(lines.length-1)/2)*50));
      drawPixelBox(ctx,50,1019,800,73,t.bgAlt,t.border,null,5,2);
      icon(ctx,'cards',75,1032,3,t.accent);
      text(ctx,'拿着这张卡去现场找你的相爱相杀对象认亲 / 对线吧！',145,1055,690,25,t.text);
    }
    stamps.forEach((stamp,i)=>{
      const x=stamps.length===1 ? 450 : 303+294*i;
      drawRubberStamp(ctx,stamp,x,note ? 1037 : 924,i ? 7 : -7,sp.hidden);
    });
    if (note) {
      text(ctx,(payload.sender||'你的 AI 搭档')+'   ×   MBAI   /   2026',54,1136,634,26,t.borderLight);
    } else {
      text(ctx,'16 COMMON   /   3 SSR   /   1 UR',51,1136,620,23,t.borderLight);
    }
    drawZbar(ctx);
  }
  return {findSpecies, renderFront, renderSampleFront, renderBack};
}

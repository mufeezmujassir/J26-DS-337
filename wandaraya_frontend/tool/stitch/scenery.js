/** Small decorative landscape illustrations for missing preview photos. */
function landscape(alt){
 const coast=/coast|bay|galle|beach/i.test(alt)
 const fort=/fort|galle/i.test(alt)
 const temple=/temple|kandy/i.test(alt)
 const arches=Array.from({length:9},(_,i)=>'<path transform="translate('+i*48+' 0)" d="M0 210V0H48V210H42V44A18 23 0 0 0 6 44V210Z"/>').join('')
 const palm='<path d="M0 0Q-6-47-31-82Q-10-67 6 0M-31-82Q-67-114-83-63Q-57-83-31-82Q-30-110-73-112Q-55-121-31-82Q-14-127 7-110Q-22-102-31-82Q-4-102 17-71Q-10-86-31-82Q-56-76-57-48Q-42-76-31-82"/>'
 const scene=coast?
 '<path fill="#169a9f" d="M0 110H400V240H0Z"/><path fill="#a4e3d4" d="M0 148L335 145L200 151H0M135 127H360L228 130M0 191L400 162V240H0Z"/><path fill="#ffdc9a" d="M0 201L400 168V240H0Z"/><path fill="#24736a" d="M225 162q44-67 175-50v65z"/><g fill="#104e50" transform="translate(116 199) scale(1.4)">'+palm+'</g><g fill="#186657" transform="translate(356 152)">'+palm+'</g>'+
 (fort?'<path fill="#fffcee" d="M251 155L260 58H279L289 155Z"/><path fill="#cad9cf" d="M270 58H279L289 155H269Z"/><path fill="#123c54" d="M254 56H285V63H254ZM259 54V41L269 31L280 41V54ZM267 84H272V96H267ZM267 114H272V126H267Z"/>':''):
 '<path fill="#38867f" d="M0 125L80 77L115 94L194 54L300 123L370 83L400 100V240H0Z"/><path fill="#195e62" d="M0 140Q130 71 230 123L400 82V240H0Z"/>'+
 (temple?'<path fill="#55aca7" d="M0 151H400V240H0Z"/><path fill="#fdf2cc" d="M52 116H358V151H52ZM160 80H242V130H160Z"/><path fill="#ac573a" d="M32 120L90 94H310L372 120ZM142 92L201 44L260 92ZM151 73L201 33L251 73Z"/><path stroke="#fff2cd" stroke-width="3" d="M55 163H341M110 170H240M200 186H319"/>':
 '<g fill="#d7ab75" transform="translate(-21 99) rotate(-6)">'+arches+'<path fill="#80543e" d="M0 0H440V6H0Z"/></g><path fill="#338266" d="M0 141Q210 276 400 122V240H0Z"/>')
 return '<svg width="100%" height="100%" viewBox="0 0 400 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path fill="#98d8dc" d="M0 0H400V240H0Z"/><circle fill="#ffe3a7" cx="137" cy="69" r="42"/><path fill="#fff7df" d="M220 47q12-17 26-9q24-22 47 9M20 61q19-19 39 0"/>'+scene+'<path fill="#103f48" d="M0 171Q60 185 125 240H0ZM400 155Q370 194 245 240H400Z"/></svg>'
}
module.exports=landscape

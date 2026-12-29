// Targets follow the controls in each exported layout, excluding the navigation shell.
const actions={
 a02:'a03 a03 a04',a03:'back pick pick toggle a04',a04:'back reveal a07 a09 a05',
 a05:'back h14 h10 a06 a04',a06:'back a09 preview a05',a07:'back a08 a04',a08:'a04 a04',
 a09:'b01 preview city preview b01 b01',a10:'a04 h02',
 b01:'back c01 pick pick b02 c01',b02:'back c01 edit b03',
 b03:'back c01 pick pick pick pick pick toggle toggle toggle toggle b04',
 b04:'back c01 toggle toggle toggle toggle toggle toggle toggle toggle b05',
 b05:'back c01 pick pick minus plus b06',b06:'back c01 pick pick budget budget budget toggle b07',
 b07:'back c01 pick pick pick toggle toggle toggle toggle toggle toggle b08',
 b08:'back c01 pick pick pick pick b09',b09:'back b02 b02 b10',b10:'back toggle toggle b11',b11:'k02 c01',
 c01:'city h04 k02 k08 c05 c02 c02 c02',c01d:'h04 k02 h02 c11 c12 c02',c01t:'k02 h02 c11',
 c02:'c08 c02 j01 l01 c07 save save',c07:'back reset toggle toggle toggle toggle toggle toggle toggle toggle reset c02',
 c08:'c02 c02 preview city c09 k02',c08d:'h04 c07 k02',c08t:'c07 k02',
 c09:'back save c10 k02',c10:'back pick pick',c11:'back k03',c12:'back preview k03',
 c14:'back pick pick pick remove k02 remove k02 undo',
 h01:'k02 pick pick h16 h03 h02 k27 h16',h02:'back l04 pick pick c08 pick pick h19 k08',
 h02d:'h04 l04 k08',h02t:'k08',h03:'back h20 remove h20 h02',h04:'back read pick pick',
 h05:'edit h07 h08 h09 h10 h11 h12 logout',h07:'back toggle toggle toggle reset h05',
 h08:'back h05',h09:'back h05',h10:'back h05',h11:'back a07 preview',h12:'back preview preview',
 h13:'back preview',h14:'back preview h10',h16:'back k08 remove k08 remove',h19:'back c08 k08',h20:'back k08',
 i01:'i02',i02:'i19',i03:'i04',i04:'c09 i03',
 j01:'k02 c02 j01 l01 pick pick pick toggle j07',j07:'back toggle k08',j15:'back k12 k25',
 k01:'k02 k03 k04 k08',k02:'back pick pick preview k03',k03:'k01 k08 k37 k05 mention send',
 k04:'k01 h08 original edit k06 send',k05:'k01 k37 send',k06:'k01 k37 k07 k07 send',
 k07:'k01 k37 k08 k08 k08 send',k08:'k01 edit k09 send',k09:'k01 k37 b08 k10 send',
 k10:'k01 k37 k08 k11 send',k11:'k01 toggle toggle c09 toggle toggle c09 send',
 k11d:'h04 toggle k12 send k15',k11t:'toggle send k15',
 k12:'k01 c02 remove remove remove remove k13',k13:'k01 vote vote vote send',k14:'k01 k15',
 k15:'k01 k37 k14 send',k16:'k01 c08 k18 k18 k18 send',k17:'k01 k15 k15 k15 send',
 k18:'k01 k19',k19:'k01 k24 k20',k20:'k01 k23 k23 k21 k23 k21 send',k21:'back k23 k23',
 k22:'back preview k23',k23:'k01 k20 k20 k20 k24',k24:'k01 k25',k25:'k01 k26 k08 send',
 k26:'k01 k27',k27:'k01 k28 h02 l04 send',k28:'k01 pick pick pick k29 h09 send',
 k29:'k01 k30 k28 send',k30:'k01 k31 send',k31:'k01 toggle toggle k32 send',
 k32:'k01 k33 send',k33:'k01 k34 k28 send',k34:'k01 h02 send',k35:'k01 k08 edit send',
 k36:'k01 preview k08 k12 send',k37:'back k01 h13',
 l01:'c02 j01 l01 j15 l02',l02:'back l08 toggle j15',l04:'back l05',l05:'back preview l09',
 l06:'back l04 preview remove l04 preview remove',l08:'back preview',l09:'l01 preview'
}
const tabs={Home:'c01',Explore:'c02',Chats:'k01',Trips:'h01',Profile:'h05'}
const stages={Brief:'k08',Places:'k11',Route:'k16',Stays:'k20',Review:'k25',Ready:'k27'}
const admin={overview:'i02',destination:'i03',source:'i05',ingestion:'i06',context:'i08',group:'i11',agent:'i14',evaluation:'i15',user:'i16',consent:'i17',feedback:'i18',audit:'i19',logout:'a02'}
module.exports={actions,tabs,admin,stages}

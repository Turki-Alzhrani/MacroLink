// mm; top view, USB at bottom; Y increases towards bottom in photo.
// Board top-left relative to template top-left: 9,4.
$fn=64;
W=76; L=90; t=0.8; r=3;
board_x=9; board_y=4;
// Photo estimates only, adjust after test.
screen=[10,13]; screen_size=[30,18];
buttons=[[6,50],[22,50],[6,68],[22,68]];
button_d=9;
module at_photo(p){translate([board_x+p[0],L-board_y-p[1],-1]) children();}
difference(){
 linear_extrude(t) hull() for(x=[r,W-r],y=[r,L-r]) translate([x,y]) circle(r=r);
 at_photo(screen) translate([-screen_size[0]/2,-screen_size[1]/2,0]) cube([screen_size[0],screen_size[1],t+2]);
 for(p=buttons) at_photo(p) cylinder(d=button_d,h=t+2);
}

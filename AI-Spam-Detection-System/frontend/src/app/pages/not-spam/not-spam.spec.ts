import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NotSpam } from './not-spam';

describe('NotSpam', () => {
  let component: NotSpam;
  let fixture: ComponentFixture<NotSpam>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [NotSpam],
    }).compileComponents();

    fixture = TestBed.createComponent(NotSpam);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
